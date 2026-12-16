from datetime import datetime, timezone
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, status
from app.api.v1.endpoints.foods import FoodCreate
from app.core.dependencies import require_admin, serialize_user
from app.database.mongodb import get_database
from app.repositories.user_repository import find_duplicate_user
from app.schemas.auth import AdminUserUpdateRequest
from app.schemas.health import SiteContentPayload

router = APIRouter()


def _parse_object_id(record_id: str, label: str = "record") -> ObjectId:
    if not ObjectId.is_valid(record_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid {label} ID format.",
        )
    return ObjectId(record_id)


@router.get("/users")
async def list_all_users(_admin: dict = Depends(require_admin)):
    """Return all registered users and aggregate counts for the Admin Dashboard."""
    db = get_database()
    cursor = db.users.find({}).sort("created_at", -1)
    docs = await cursor.to_list(length=500)
    users = [serialize_user(doc) for doc in docs]
    admin_count = sum(1 for u in users if u["role"] == "admin")
    return {
        "total_users": len(users),
        "admin_count": admin_count,
        "user_count": len(users) - admin_count,
        "users": users,
    }


@router.get("/users/{user_id}")
async def get_user_detail(user_id: str, _admin: dict = Depends(require_admin)):
    """Return detailed information for a specific user."""
    db = get_database()
    oid = _parse_object_id(user_id, "user")
    doc = await db.users.find_one({"_id": oid})
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    return {"user": serialize_user(doc)}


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


@router.delete("/users/{user_id}")
async def delete_user_record(
    user_id: str,
    current_admin: dict = Depends(require_admin),
):
    """Delete a user record from MongoDB."""
    db = get_database()
    oid = _parse_object_id(user_id, "user")
    if oid == current_admin["_id"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot delete the currently signed-in administrator account.",
        )

    result = await db.users.delete_one({"_id": oid})
    if result.deleted_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    return {"message": "User deleted successfully."}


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
