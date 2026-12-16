from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from app.core.dependencies import get_current_user, serialize_user
from app.database.mongodb import get_database
from app.repositories.user_repository import find_duplicate_user
from app.schemas.auth import ProfileUpdateRequest

router = APIRouter()


@router.get("/me")
async def get_my_profile(current_user: dict = Depends(get_current_user)):
    """Fetch the authenticated user's profile."""
    return {"user": serialize_user(current_user)}


@router.put("/me")
async def update_my_profile(
    payload: ProfileUpdateRequest,
    current_user: dict = Depends(get_current_user),
):
    """Update the authenticated user's profile in MongoDB."""
    db = get_database()
    conflict = await find_duplicate_user(
        db,
        payload.email,
        payload.username,
        exclude_user_id=current_user["_id"],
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
        "gender": payload.gender or current_user.get("gender", ""),
        "updated_at": datetime.now(timezone.utc),
    }
    await db.users.update_one({"_id": current_user["_id"]}, {"$set": updates})
    updated = await db.users.find_one({"_id": current_user["_id"]})
    return {
        "message": "Profile updated successfully.",
        "user": serialize_user(updated),
    }
