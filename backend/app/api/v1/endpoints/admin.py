from datetime import datetime, timezone
import shutil
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, status
from app.api.v1.endpoints.diet_plans import send_diet_plan_for_user
from app.api.v1.endpoints.foods import FoodCreate
from app.api.v1.endpoints.prescriptions import UPLOAD_ROOT
from app.api.v1.endpoints.wellness import send_daily_alert_for_user
from app.core.dependencies import require_admin, serialize_user
from app.database.mongodb import get_database
from app.repositories.otp_repository import mask_email
from app.repositories.user_repository import find_duplicate_user
from app.schemas.auth import AdminUserUpdateRequest
from app.schemas.health import SiteContentPayload
from app.services.email_service import EmailDeliveryConfigError, EmailDeliveryError

router = APIRouter()


def _parse_object_id(record_id: str, label: str = "record") -> ObjectId:
    if not ObjectId.is_valid(record_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid {label} ID format.",
        )
    return ObjectId(record_id)


def _iso(val):
    return val.isoformat() if hasattr(val, "isoformat") else val


@router.get("/users")
async def list_all_users(_admin: dict = Depends(require_admin)):
    """Return all registered users with lightweight profile/plan counts for the Admin Dashboard."""
    db = get_database()
    cursor = db.users.find({}).sort("created_at", -1)
    docs = await cursor.to_list(length=500)

    profiles_by_user = {}
    hp_col = getattr(db, "health_profiles", None)
    if hp_col is not None:
        hp_docs = await hp_col.find({}).limit(500).to_list(length=500)
        for hp in hp_docs:
            profiles_by_user[str(hp.get("user_id"))] = hp

    plans_count_by_user = {}
    plans_col = getattr(db, "diet_plans", None)
    if plans_col is not None:
        plan_docs = await plans_col.find({}, {"user_id": 1}).limit(1000).to_list(length=1000)
        for p in plan_docs:
            uid = str(p.get("user_id"))
            plans_count_by_user[uid] = plans_count_by_user.get(uid, 0) + 1

    users = []
    for doc in docs:
        serialized = serialize_user(doc)
        uid = serialized["id"]
        hp = profiles_by_user.get(uid)
        serialized["email_verified"] = bool(doc.get("email_verified", True))
        serialized["dietary_preference"] = hp.get("dietary_preference") if hp else None
        serialized["has_health_profile"] = hp is not None
        serialized["diet_plans_count"] = plans_count_by_user.get(uid, 0)
        users.append(serialized)

    admin_count = sum(1 for u in users if u["role"] == "admin")
    return {
        "total_users": len(users),
        "admin_count": admin_count,
        "user_count": len(users) - admin_count,
        "users": users,
    }


@router.get("/users/{user_id}")
async def get_user_detail(user_id: str, _admin: dict = Depends(require_admin)):
    """Return complete user account, health profile, wellness goals, plans, and activity details."""
    db = get_database()
    oid = _parse_object_id(user_id, "user")
    doc = await db.users.find_one({"_id": oid})
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    uid = str(oid)
    user_payload = serialize_user(doc)
    user_payload["email_verified"] = bool(doc.get("email_verified", True))

    hp_col = getattr(db, "health_profiles", None)
    hp_doc = await hp_col.find_one({"user_id": uid}) if hp_col is not None else None
    health_profile = None
    if hp_doc:
        health_profile = {
            "age": hp_doc.get("age"),
            "gender": hp_doc.get("gender", ""),
            "height_cm": hp_doc.get("height_cm"),
            "weight_kg": hp_doc.get("weight_kg"),
            "bmi": hp_doc.get("bmi"),
            "activity_level": hp_doc.get("activity_level", ""),
            "calorie_goal": hp_doc.get("calorie_goal"),
            "dietary_preference": hp_doc.get("dietary_preference", ""),
            "health_conditions": hp_doc.get("health_conditions", []),
            "allergies": hp_doc.get("allergies", []),
            "avoided_foods": hp_doc.get("avoided_foods", []),
            "health_concerns": hp_doc.get("health_concerns", ""),
            "other_notes": hp_doc.get("other_notes", ""),
            "updated_at": _iso(hp_doc.get("updated_at")),
        }

    settings_col = getattr(db, "user_settings", None)
    settings_doc = await settings_col.find_one({"user_id": uid}) if settings_col is not None else None
    wellness_settings = None
    if settings_doc:
        wellness_settings = {
            "calorie_goal": settings_doc.get("calorie_goal"),
            "protein_goal_g": settings_doc.get("protein_goal_g"),
            "carbs_goal_g": settings_doc.get("carbs_goal_g"),
            "fats_goal_g": settings_doc.get("fats_goal_g"),
            "water_goal_ml": settings_doc.get("water_goal_ml"),
            "steps_goal": settings_doc.get("steps_goal"),
            "target_weight_kg": settings_doc.get("target_weight_kg"),
        }

    plans_col = getattr(db, "diet_plans", None)
    plan_docs = (
        await plans_col.find({"user_id": uid}).sort("created_at", -1).limit(15).to_list(length=15)
        if plans_col is not None
        else []
    )
    diet_plans = [
        {
            "id": str(p["_id"]),
            "duration_days": p.get("duration_days"),
            "duration_mode": p.get("duration_mode", "custom"),
            "dietary_preference": p.get("dietary_preference", ""),
            "user_requirement": p.get("user_requirement", ""),
            "adherence_percent": int((p.get("adherence_summary") or {}).get("adherence_percent") or 0),
            "requires_professional_review": bool(p.get("requires_professional_review", False)),
            "medical_risk_flags": p.get("medical_risk_flags", []),
            "created_at": _iso(p.get("created_at")),
        }
        for p in plan_docs
    ]

    rx_col = getattr(db, "prescriptions", None)
    rx_docs = (
        await rx_col.find({"user_id": uid}).sort("created_at", -1).limit(15).to_list(length=15)
        if rx_col is not None
        else []
    )
    prescriptions = [
        {
            "id": str(r["_id"]),
            "file_name": r.get("file_name", ""),
            "confirmed": bool(r.get("confirmed", False)),
            "diagnosis": r.get("diagnosis", "") if r.get("confirmed") else "",
            "dietary_restrictions": r.get("dietary_restrictions", []) if r.get("confirmed") else [],
            "created_at": _iso(r.get("created_at")),
        }
        for r in rx_docs
    ]

    intake_col = getattr(db, "food_intake", None)
    intake_docs = (
        await intake_col.find({"user_id": uid}).sort("created_at", -1).limit(50).to_list(length=50)
        if intake_col is not None
        else []
    )
    recent_intake = [
        {
            "id": str(i["_id"]),
            "intake_date": i.get("intake_date", ""),
            "meal_type": i.get("meal_type", ""),
            "food_name": i.get("food_name", ""),
            "quantity_grams": i.get("quantity_grams", 0),
            "calories_consumed": i.get("calories_consumed", 0),
        }
        for i in intake_docs[:8]
    ]

    water_col = getattr(db, "water_logs", None)
    water_docs = await water_col.find({"user_id": uid}).limit(60).to_list(length=60) if water_col is not None else []

    activity_col = getattr(db, "activity_logs", None)
    activity_docs = await activity_col.find({"user_id": uid}).limit(100).to_list(length=100) if activity_col is not None else []

    weight_col = getattr(db, "weight_logs", None)
    weight_docs = (
        await weight_col.find({"user_id": uid}).sort("recorded_date", -1).limit(30).to_list(length=30)
        if weight_col is not None
        else []
    )

    grocery_col = getattr(db, "grocery_items", None)
    grocery_docs = await grocery_col.find({"user_id": uid}).limit(150).to_list(length=150) if grocery_col is not None else []

    return {
        "user": user_payload,
        "details": {
            "health_profile": health_profile,
            "wellness_settings": wellness_settings,
            "diet_plans": diet_plans,
            "prescriptions": prescriptions,
            "recent_intake": recent_intake,
            "activity_summary": {
                "total_diet_plans": len(diet_plans),
                "total_prescriptions": len(prescriptions),
                "total_intake_logs": len(intake_docs),
                "total_water_days": len(water_docs),
                "total_workouts": len(activity_docs),
                "total_weight_logs": len(weight_docs),
                "latest_weight_kg": weight_docs[0].get("weight_kg") if weight_docs else (hp_doc.get("weight_kg") if hp_doc else None),
                "total_grocery_items": len(grocery_docs),
            },
        },
    }


@router.put("/users/{user_id}")
async def update_user_record(
    user_id: str,
    payload: AdminUserUpdateRequest,
    current_admin: dict = Depends(require_admin),
):
    """Update a user's profile details or role from the Admin Dashboard."""
    db = get_database()
    oid = _parse_object_id(user_id, "user")
    existing = await db.users.find_one({"_id": oid})
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    if oid == current_admin["_id"] and payload.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot remove your own administrator role.",
        )

    conflict = await find_duplicate_user(
        db,
        payload.email,
        payload.username,
        exclude_user_id=oid,
    )
    if conflict:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=conflict)

    updates = {
        "full_name": payload.full_name,
        "email": payload.email.strip().lower(),
        "mobile_number": payload.mobile_number,
        "username": payload.username,
        "username_lower": payload.username.lower(),
        "age": payload.age,
        "gender": payload.gender or existing.get("gender", ""),
        "role": payload.role,
        "updated_at": datetime.now(timezone.utc),
    }
    await db.users.update_one({"_id": oid}, {"$set": updates})
    updated = await db.users.find_one({"_id": oid})
    return {
        "message": "User updated successfully.",
        "user": serialize_user(updated),
    }


_USER_DATA_COLLECTIONS = (
    "health_profiles",
    "prescriptions",
    "prescription_errors",
    "diet_plans",
    "chat_messages",
    "recommendations",
    "food_intake",
    "meal_plans",
    "water_logs",
    "activity_logs",
    "weight_logs",
    "grocery_items",
    "notifications",
    "user_settings",
)


@router.delete("/users/{user_id}")
async def delete_user_record(
    user_id: str,
    current_admin: dict = Depends(require_admin),
):
    """Delete a user account and cascade-delete all user-generated data and uploaded files."""
    db = get_database()
    oid = _parse_object_id(user_id, "user")
    if oid == current_admin["_id"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot delete the currently signed-in administrator account.",
        )

    existing = await db.users.find_one({"_id": oid})
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    uid_str = str(oid)
    user_email = (existing.get("email") or "").strip().lower()

    deleted_records: dict[str, int] = {}
    for col_name in _USER_DATA_COLLECTIONS:
        col = getattr(db, col_name, None)
        if col is not None and hasattr(col, "delete_many"):
            res = await col.delete_many({"user_id": uid_str})
            count = res if isinstance(res, int) else int(getattr(res, "deleted_count", 0) or 0)
            if count > 0:
                deleted_records[col_name] = count

    if user_email:
        otp_col = getattr(db, "otp_codes", None)
        if otp_col is not None and hasattr(otp_col, "delete_many"):
            res = await otp_col.delete_many({"email": user_email})
            count = res if isinstance(res, int) else int(getattr(res, "deleted_count", 0) or 0)
            if count > 0:
                deleted_records["otp_codes"] = count

    user_upload_dir = UPLOAD_ROOT / uid_str
    if user_upload_dir.exists() and user_upload_dir.is_dir():
        shutil.rmtree(user_upload_dir, ignore_errors=True)

    await db.users.delete_one({"_id": oid})

    total_removed = sum(deleted_records.values())
    return {
        "message": (
            f"User and {total_removed} generated record(s) deleted successfully."
            if total_removed
            else "User deleted successfully."
        ),
        "deleted_user_id": uid_str,
        "deleted_records": deleted_records,
    }


@router.get("/diet-plans")
async def list_diet_plans_for_admin(_admin: dict = Depends(require_admin)):
    """List diet plan metadata (excluding raw prescription files) for admin oversight."""
    db = get_database()
    cursor = db.diet_plans.find(
        {},
        {
            "user_id": 1,
            "user_name": 1,
            "duration_days": 1,
            "dietary_preference": 1,
            "requires_professional_review": 1,
            "medical_risk_flags": 1,
            "created_at": 1,
        },
    ).sort("created_at", -1).limit(100)
    docs = await cursor.to_list(length=100)
    plans = []
    for doc in docs:
        created = doc.get("created_at")
        plans.append(
            {
                "id": str(doc["_id"]),
                "user_id": doc.get("user_id"),
                "user_name": doc.get("user_name", "User"),
                "duration_days": doc.get("duration_days"),
                "dietary_preference": doc.get("dietary_preference"),
                "requires_professional_review": bool(doc.get("requires_professional_review", False)),
                "risk_count": len(doc.get("medical_risk_flags", [])),
                "created_at": created.isoformat() if hasattr(created, "isoformat") else created,
            }
        )
    return {"total_plans": len(plans), "plans": plans}


@router.post("/users/{user_id}/send-daily-alert-email")
async def admin_send_user_daily_alert(
    user_id: str,
    _admin: dict = Depends(require_admin),
):
    """Send today's Daily Nutrition & Meal Alert email to a registered user."""
    db = get_database()
    oid = _parse_object_id(user_id, "user")
    target_user = await db.users.find_one({"_id": oid})
    if not target_user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    try:
        recipient = await send_daily_alert_for_user(db, target_user)
    except EmailDeliveryConfigError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except EmailDeliveryError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc

    return {
        "message": f"Daily nutrition & meal alert sent to {mask_email(recipient)}.",
        "email": mask_email(recipient),
    }


@router.post("/users/{user_id}/send-diet-plan-email")
async def admin_send_user_latest_diet_plan(
    user_id: str,
    _admin: dict = Depends(require_admin),
):
    """Email the user's latest saved diet plan (with PDF attachment) to their inbox."""
    db = get_database()
    oid = _parse_object_id(user_id, "user")
    target_user = await db.users.find_one({"_id": oid})
    if not target_user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    plans_col = getattr(db, "diet_plans", None)
    latest_docs = (
        await plans_col.find({"user_id": str(oid)}).sort("created_at", -1).limit(1).to_list(length=1)
        if plans_col is not None
        else []
    )
    if not latest_docs:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="This user has not generated any diet plan yet.",
        )

    await send_diet_plan_for_user(db, target_user, latest_docs[0], raise_on_error=True)
    recipient_email = (target_user.get("email") or "").strip()
    return {
        "message": f"Latest diet plan emailed to {mask_email(recipient_email)}.",
        "email": mask_email(recipient_email),
    }


@router.post("/diet-plans/{plan_id}/send-email")
async def admin_send_diet_plan_email(
    plan_id: str,
    _admin: dict = Depends(require_admin),
):
    """Email a specific diet plan record (with PDF attachment) to its owner."""
    db = get_database()
    oid = _parse_object_id(plan_id, "diet plan")
    plan_doc = await db.diet_plans.find_one({"_id": oid})
    if not plan_doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Diet plan not found.")

    owner_id = str(plan_doc.get("user_id") or "")
    target_user = (
        await db.users.find_one({"_id": ObjectId(owner_id)})
        if ObjectId.is_valid(owner_id)
        else None
    )
    if not target_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Plan owner user account no longer exists.",
        )

    await send_diet_plan_for_user(db, target_user, plan_doc, raise_on_error=True)
    recipient_email = (target_user.get("email") or "").strip()
    return {
        "message": f"Diet plan emailed to {mask_email(recipient_email)}.",
        "email": mask_email(recipient_email),
    }


@router.get("/prescription-errors")
async def list_prescription_errors(_admin: dict = Depends(require_admin)):
    """Monitor prescription OCR/processing errors without exposing sensitive health text."""
    db = get_database()
    cursor = db.prescription_errors.find({}).sort("created_at", -1).limit(50)
    docs = await cursor.to_list(length=50)
    errors = []
    for doc in docs:
        created = doc.get("created_at")
        errors.append(
            {
                "id": str(doc["_id"]),
                "user_id": doc.get("user_id"),
                "file_name": doc.get("file_name", ""),
                "error_message": doc.get("error_message", ""),
                "created_at": created.isoformat() if hasattr(created, "isoformat") else created,
            }
        )
    return {"total_errors": len(errors), "errors": errors}


@router.get("/foods")
async def admin_list_foods(_admin: dict = Depends(require_admin)):
    """List all food and nutrition records for Admin management."""
    db = get_database()
    cursor = db.foods.find({}).limit(200)
    docs = await cursor.to_list(length=200)
    for doc in docs:
        doc["_id"] = str(doc["_id"])
    return {"foods": docs}


@router.post("/foods", status_code=status.HTTP_201_CREATED)
async def admin_create_food(payload: FoodCreate, _admin: dict = Depends(require_admin)):
    """Add a new food record from the Admin Dashboard."""
    db = get_database()
    food_data = payload.model_dump()
    food_data["food_name"] = food_data["food_name"].strip()
    food_data["food_category"] = food_data["food_category"].strip()
    food_data["is_active"] = True
    result = await db.foods.insert_one(food_data)
    food_data["_id"] = str(result.inserted_id)
    return {"message": "Food added successfully.", "food": food_data}


@router.put("/foods/{food_id}")
async def admin_update_food(
    food_id: str,
    payload: FoodCreate,
    _admin: dict = Depends(require_admin),
):
    """Update an existing food nutrition record."""
    db = get_database()
    oid = _parse_object_id(food_id, "food")
    updates = payload.model_dump()
    updates["food_name"] = updates["food_name"].strip()
    updates["food_category"] = updates["food_category"].strip()
    result = await db.foods.update_one({"_id": oid}, {"$set": updates})
    if result.matched_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Food not found.")
    updated = await db.foods.find_one({"_id": oid})
    updated["_id"] = str(updated["_id"])
    return {"message": "Food updated successfully.", "food": updated}


@router.delete("/foods/{food_id}")
async def admin_delete_food(food_id: str, _admin: dict = Depends(require_admin)):
    """Delete a food record from MongoDB."""
    db = get_database()
    oid = _parse_object_id(food_id, "food")
    result = await db.foods.delete_one({"_id": oid})
    if result.deleted_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Food not found.")
    return {"message": "Food deleted successfully."}


@router.put("/content")
async def admin_update_site_content(
    payload: SiteContentPayload,
    _admin: dict = Depends(require_admin),
):
    """Update dynamic website Home/About content stored in MongoDB."""
    db = get_database()
    doc = {
        "key": "main",
        **payload.model_dump(),
        "updated_at": datetime.now(timezone.utc),
    }
    await db.site_content.update_one({"key": "main"}, {"$set": doc}, upsert=True)
    return {"message": "Website content updated successfully.", "content": payload.model_dump()}
