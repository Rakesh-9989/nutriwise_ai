from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, Query
from app.core.dependencies import get_current_user
from app.database.mongodb import get_database
from app.repositories.otp_repository import mask_email
from app.schemas.health import HealthProfilePayload
from app.services.email_service import (
    EmailDeliveryConfigError,
    EmailDeliveryError,
    send_health_profile_email,
)

router = APIRouter()


def _calculate_bmi(height_cm: Optional[float], weight_kg: Optional[float]) -> Optional[float]:
    """Calculate BMI = weight(kg) / (height(m)^2) rounded to 1 decimal place."""
    if not height_cm or not weight_kg or height_cm <= 0:
        return None
    height_m = height_cm / 100.0
    return round(weight_kg / (height_m * height_m), 1)


def _estimate_calorie_goal(
    age: Optional[int],
    gender: str,
    height_cm: Optional[float],
    weight_kg: Optional[float],
    activity_level: str,
) -> Optional[int]:
    """Estimate daily maintenance calorie goal using Mifflin-St Jeor when metrics exist."""
    if not weight_kg or not height_cm or not age:
        return None
    base = 10 * weight_kg + 6.25 * height_cm - 5 * age
    offset = 5 if gender == "male" else -161 if gender == "female" else -78
    multipliers = {
        "sedentary": 1.2,
        "light": 1.375,
        "moderate": 1.55,
        "active": 1.725,
    }
    mult = multipliers.get(activity_level, 1.45)
    return int(round((base + offset) * mult))


def _serialize_profile(doc: dict, user: dict) -> dict:
    updated = doc.get("updated_at")
    height_cm = doc.get("height_cm")
    weight_kg = doc.get("weight_kg")
    bmi = doc.get("bmi") if doc.get("bmi") is not None else _calculate_bmi(height_cm, weight_kg)
    return {
        "user_id": str(user["_id"]),
        "age": doc.get("age", user.get("age")),
        "gender": doc.get("gender", user.get("gender", "prefer_not_to_say")),
        "height_cm": height_cm,
        "weight_kg": weight_kg,
        "bmi": bmi,
        "activity_level": doc.get("activity_level", "moderate"),
        "calorie_goal": doc.get("calorie_goal"),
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


async def send_health_profile_for_user(
    current_user: dict,
    serialized_profile: dict,
    *,
    send_email: bool = True,
) -> tuple[bool, str]:
    """Email the saved Health Profile summary to the user when enabled and email is configured."""
    if not send_email:
        return False, "skipped"

    recipient_email = (current_user.get("email") or "").strip()
    if not recipient_email:
        return False, "No verified email address found."

    user_name = (
        current_user.get("full_name")
        or current_user.get("username")
        or "NutriWise User"
    )
    try:
        await send_health_profile_email(
            recipient=recipient_email,
            user_name=user_name,
            profile=serialized_profile,
        )
        return True, f"Health profile summary sent to {mask_email(recipient_email)}."
    except (EmailDeliveryConfigError, EmailDeliveryError, Exception) as exc:
        return False, str(exc)


@router.put("/me")
async def upsert_my_health_profile(
    payload: HealthProfilePayload,
    send_email: bool = Query(default=True),
    current_user: dict = Depends(get_current_user),
):
    """Save or update the authenticated user's health information in MongoDB."""
    db = get_database()
    user_id = str(current_user["_id"])
    now = datetime.now(timezone.utc)
    bmi = _calculate_bmi(payload.height_cm, payload.weight_kg)
    calorie_goal = payload.calorie_goal or _estimate_calorie_goal(
        payload.age,
        payload.gender,
        payload.height_cm,
        payload.weight_kg,
        payload.activity_level,
    )

    profile_doc = {
        "user_id": user_id,
        "age": payload.age,
        "gender": payload.gender.strip(),
        "height_cm": payload.height_cm,
        "weight_kg": payload.weight_kg,
        "bmi": bmi,
        "activity_level": payload.activity_level,
        "calorie_goal": calorie_goal,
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
    serialized = _serialize_profile(profile_doc, current_user)
    email_sent, email_status = await send_health_profile_for_user(
        current_user,
        serialized,
        send_email=send_email,
    )
    return {
        "message": "Health information saved successfully.",
        "profile": serialized,
        "email_sent": email_sent,
        "email_status": email_status,
    }
