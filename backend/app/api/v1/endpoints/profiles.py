from datetime import datetime, timezone
from fastapi import APIRouter, Depends
from app.core.dependencies import get_current_user
from app.database.mongodb import get_database
from app.schemas.health import HealthProfilePayload

router = APIRouter()


def _serialize_profile(doc: dict, user: dict) -> dict:
    updated = doc.get("updated_at")
    return {
        "user_id": str(user["_id"]),
        "age": doc.get("age", user.get("age")),
        "gender": doc.get("gender", user.get("gender", "prefer_not_to_say")),
        "health_conditions": doc.get("health_conditions", []),
        "allergies": doc.get("allergies", []),
        "avoided_foods": doc.get("avoided_foods", []),
        "dietary_preference": doc.get("dietary_preference", "Vegetarian"),
        "health_concerns": doc.get("health_concerns", ""),
        "other_notes": doc.get("other_notes", ""),
        "updated_at": updated.isoformat() if hasattr(updated, "isoformat") else updated,
    }


@router.get("/me")
async def get_my_health_profile(current_user: dict = Depends(get_current_user)):
    """Return the authenticated user's health information profile."""
    db = get_database()
    user_id = str(current_user["_id"])
    doc = await db.health_profiles.find_one({"user_id": user_id})
    return {"profile": _serialize_profile(doc or {}, current_user)}


@router.put("/me")
async def upsert_my_health_profile(
    payload: HealthProfilePayload,
    current_user: dict = Depends(get_current_user),
):
    """Save or update the authenticated user's health information in MongoDB."""
    db = get_database()
    user_id = str(current_user["_id"])
    now = datetime.now(timezone.utc)

    profile_doc = {
        "user_id": user_id,
        "age": payload.age,
        "gender": payload.gender.strip(),
        "health_conditions": [c.strip() for c in payload.health_conditions if c.strip()],
        "allergies": [a.strip() for a in payload.allergies if a.strip()],
        "avoided_foods": [f.strip() for f in payload.avoided_foods if f.strip()],
        "dietary_preference": payload.dietary_preference,
        "health_concerns": payload.health_concerns.strip(),
        "other_notes": payload.other_notes.strip(),
        "updated_at": now,
    }
    await db.health_profiles.update_one(
        {"user_id": user_id},
        {"$set": profile_doc},
        upsert=True,
    )
    return {
        "message": "Health information saved successfully.",
        "profile": _serialize_profile(profile_doc, current_user),
    }
