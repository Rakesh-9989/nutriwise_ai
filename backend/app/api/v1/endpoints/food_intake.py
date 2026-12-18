from datetime import datetime, timezone
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Query, status
from app.core.dependencies import get_current_user
from app.database.mongodb import get_database
from app.schemas.health import FoodIntakeCreate

router = APIRouter()


def _serialize_intake(doc: dict) -> dict:
    created = doc.get("created_at")
    return {
        "id": str(doc["_id"]),
        "user_id": doc.get("user_id"),
        "food_id": doc.get("food_id"),
        "food_name": doc.get("food_name", ""),
        "meal_type": doc.get("meal_type", "lunch"),
        "intake_date": doc.get("intake_date", ""),
        "quantity_grams": doc.get("quantity_grams", 0),
        "calories_consumed": doc.get("calories_consumed", 0),
        "protein_g": doc.get("protein_g", 0),
        "carbohydrates_g": doc.get("carbohydrates_g", 0),
        "fats_g": doc.get("fats_g", 0),
        "fiber_g": doc.get("fiber_g", 0),
        "weight_kg": doc.get("weight_kg"),
        "created_at": created.isoformat() if hasattr(created, "isoformat") else created,
    }


@router.get("/")
async def list_food_intake(
    intake_date: str = Query(default="", max_length=20),
    current_user: dict = Depends(get_current_user),
):
    """List logged food intake entries and calculate daily calorie/macro summary."""
    db = get_database()
    user_id = str(current_user["_id"])
    target_date = intake_date.strip() or datetime.now(timezone.utc).date().isoformat()

    cursor = db.food_intake.find({"user_id": user_id}).sort("created_at", -1).limit(100)
    all_docs = await cursor.to_list(length=100)
    entries = [_serialize_intake(d) for d in all_docs]

    today_entries = [e for e in entries if e.get("intake_date") == target_date]
    total_calories = round(sum(float(e.get("calories_consumed") or 0) for e in today_entries), 1)
    total_protein = round(sum(float(e.get("protein_g") or 0) for e in today_entries), 1)
    total_carbs = round(sum(float(e.get("carbohydrates_g") or 0) for e in today_entries), 1)
    total_fats = round(sum(float(e.get("fats_g") or 0) for e in today_entries), 1)
    total_fiber = round(sum(float(e.get("fiber_g") or 0) for e in today_entries), 1)

    profile = await db.health_profiles.find_one({"user_id": user_id}) or {}
    calorie_goal = profile.get("calorie_goal") or 2000

    return {
        "date": target_date,
        "summary": {
            "total_calories": total_calories,
            "total_protein": total_protein,
            "total_carbohydrates": total_carbs,
            "total_fats": total_fats,
            "total_fiber": total_fiber,
            "calorie_goal": calorie_goal,
            "remaining_calories": round(calorie_goal - total_calories, 1),
        },
        "entries": entries,
    }


@router.post("/", status_code=status.HTTP_201_CREATED)
async def log_food_intake(
    payload: FoodIntakeCreate,
    current_user: dict = Depends(get_current_user),
):
    """Log food consumed (with nutrient scaling by grams) and optional weight tracking."""
    db = get_database()
    user_id = str(current_user["_id"])
    now = datetime.now(timezone.utc)
    intake_date = (payload.intake_date or now.date().isoformat()).strip()

    food_name = (payload.food_name or "").strip()
    nut = {
        "calories": float(payload.calories_per_100g or 0),
        "protein": 0.0,
        "carbohydrates": 0.0,
        "fats": 0.0,
        "fiber": 0.0,
    }
    food_id_str = None

    if payload.food_id:
        if not ObjectId.is_valid(payload.food_id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid food_id format.",
            )
        food_doc = await db.foods.find_one({"_id": ObjectId(payload.food_id)})
        if not food_doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Selected food was not found in the Food Database.",
            )
        food_id_str = str(food_doc["_id"])
        food_name = food_doc.get("food_name", food_name)
        db_nut = food_doc.get("nutrition_per_100g", {})
        nut = {
            "calories": float(db_nut.get("calories") or 0),
            "protein": float(db_nut.get("protein") or 0),
            "carbohydrates": float(db_nut.get("carbohydrates") or 0),
            "fats": float(db_nut.get("fats") or 0),
            "fiber": float(db_nut.get("fiber") or 0),
        }
    elif not food_name:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Provide either a food_id from the Food Database or a food_name.",
        )

    factor = payload.quantity_grams / 100.0
    doc = {
        "user_id": user_id,
        "food_id": food_id_str,
        "food_name": food_name,
        "meal_type": payload.meal_type,
        "intake_date": intake_date,
        "quantity_grams": round(payload.quantity_grams, 1),
        "calories_consumed": round(nut["calories"] * factor, 1),
        "protein_g": round(nut["protein"] * factor, 1),
        "carbohydrates_g": round(nut["carbohydrates"] * factor, 1),
        "fats_g": round(nut["fats"] * factor, 1),
        "fiber_g": round(nut["fiber"] * factor, 1),
        "weight_kg": payload.weight_kg,
        "created_at": now,
    }
    res = await db.food_intake.insert_one(doc)
    doc["_id"] = res.inserted_id

    if payload.weight_kg is not None:
        profile = await db.health_profiles.find_one({"user_id": user_id}) or {}
        h_cm = profile.get("height_cm")
        bmi = (
            round(payload.weight_kg / ((h_cm / 100.0) ** 2), 1)
            if h_cm and h_cm > 0
            else profile.get("bmi")
        )
        await db.health_profiles.update_one(
            {"user_id": user_id},
            {"$set": {"weight_kg": payload.weight_kg, "bmi": bmi, "updated_at": now}},
            upsert=True,
        )

    return {
        "message": f"Logged {doc['quantity_grams']}g of {doc['food_name']} ({doc['calories_consumed']} kcal).",
        "entry": _serialize_intake(doc),
    }


@router.delete("/{intake_id}")
async def delete_food_intake(
    intake_id: str,
    current_user: dict = Depends(get_current_user),
):
    """Delete a logged food intake record owned by the authenticated user."""
    if not ObjectId.is_valid(intake_id):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid intake ID.")
    db = get_database()
    result = await db.food_intake.delete_one(
        {"_id": ObjectId(intake_id), "user_id": str(current_user["_id"])}
    )
    if result.deleted_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Intake record not found.")
    return {"message": "Food intake record deleted."}
