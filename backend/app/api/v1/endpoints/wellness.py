from datetime import datetime, timezone
import logging
from typing import Any, Dict, List, Optional
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Response, status
from app.core.dependencies import get_current_user
from app.database.mongodb import get_database
from app.repositories.otp_repository import mask_email
from app.schemas.health import (
    ActivityLogCreate,
    GroceryItemCreate,
    GroceryItemToggle,
    NotificationPreferencePayload,
    WaterLogUpdate,
    WeightLogCreate,
)
from app.services.diet_planner import generate_diet_plan_pdf
from app.services.email_service import (
    EmailDeliveryConfigError,
    EmailDeliveryError,
    send_daily_alert_email,
)
from app.services.wellness_service import (
    build_analytics_series,
    classify_bmi,
    estimate_activity_metrics,
    extract_groceries_from_plan,
    generate_wellness_report_csv,
    generate_wellness_report_pdf,
    resolve_wellness_settings,
    today_iso,
)

router = APIRouter()
logger = logging.getLogger(__name__)


def _serialize_activity(doc: Dict[str, Any]) -> Dict[str, Any]:
    created = doc.get("created_at")
    return {
        "id": str(doc["_id"]),
        "user_id": doc.get("user_id"),
        "workout_type": doc.get("workout_type", "Walking"),
        "duration_minutes": int(doc.get("duration_minutes") or 0),
        "steps": int(doc.get("steps") or 0),
        "calories_burned": float(doc.get("calories_burned") or 0),
        "distance_km": float(doc.get("distance_km") or 0),
        "activity_date": doc.get("activity_date", ""),
        "notes": doc.get("notes", ""),
        "created_at": created.isoformat() if hasattr(created, "isoformat") else created,
    }


def _serialize_weight(doc: Dict[str, Any]) -> Dict[str, Any]:
    created = doc.get("created_at")
    return {
        "id": str(doc["_id"]),
        "user_id": doc.get("user_id"),
        "weight_kg": float(doc.get("weight_kg") or 0),
        "bmi": doc.get("bmi"),
        "recorded_date": doc.get("recorded_date", ""),
        "note": doc.get("note", ""),
        "created_at": created.isoformat() if hasattr(created, "isoformat") else created,
    }


def _serialize_grocery(doc: Dict[str, Any]) -> Dict[str, Any]:
    created = doc.get("created_at")
    return {
        "id": str(doc["_id"]),
        "name": doc.get("name", ""),
        "category": doc.get("category", "Produce"),
        "quantity": doc.get("quantity", "1 pack"),
        "estimated_price": float(doc.get("estimated_price") or 0),
        "checked": bool(doc.get("checked", False)),
        "source": doc.get("source", "Manual"),
        "created_at": created.isoformat() if hasattr(created, "isoformat") else created,
    }


def _serialize_notification(doc: Dict[str, Any]) -> Dict[str, Any]:
    created = doc.get("created_at")
    return {
        "id": str(doc["_id"]),
        "category": doc.get("category", "goal"),
        "title": doc.get("title", ""),
        "message": doc.get("message", ""),
        "scheduled_time": doc.get("scheduled_time", "Today"),
        "is_read": bool(doc.get("is_read", False)),
        "created_at": created.isoformat() if hasattr(created, "isoformat") else created,
    }


async def _ensure_starter_notifications(db, user_id: str) -> List[Dict[str, Any]]:
    existing = await db.notifications.find({"user_id": user_id}).sort("created_at", -1).limit(50).to_list(length=50)
    if existing:
        return existing

    now = datetime.now(timezone.utc)
    starter_docs = [
        {
            "user_id": user_id,
            "category": "meal",
            "title": "Breakfast & Macro Window",
            "message": "Log your morning meal in Macronutrient Tracker to stay on top of your protein target.",
            "scheduled_time": "08:30 AM",
            "is_read": False,
            "system_key": "starter_meal",
            "created_at": now,
        },
        {
            "user_id": user_id,
            "category": "water",
            "title": "Hydration Check-In",
            "message": "Sip a 250 ml glass of water between meals to hit your daily hydration goal.",
            "scheduled_time": "11:00 AM",
            "is_read": False,
            "system_key": "starter_water",
            "created_at": now,
        },
        {
            "user_id": user_id,
            "category": "activity",
            "title": "Evening Movement Reminder",
            "message": "A brisk 20-minute post-meal walk helps glucose control and adds ~2,000 steps.",
            "scheduled_time": "06:00 PM",
            "is_read": False,
            "system_key": "starter_activity",
            "created_at": now,
        },
        {
            "user_id": user_id,
            "category": "goal",
            "title": "NutriWise AI Plan Ready",
            "message": "Review today's meal schedule and mark Followed or Did Not Follow to keep AI recommendations tuned.",
            "scheduled_time": "Daily",
            "is_read": True,
            "system_key": "starter_goal",
            "created_at": now,
        },
    ]
    for doc in starter_docs:
        res = await db.notifications.insert_one(doc)
        doc["_id"] = res.inserted_id
    return starter_docs


async def _compute_overview(db, user_id: str, target_date: str) -> Dict[str, Any]:
    profile = await db.health_profiles.find_one({"user_id": user_id}) or {}
    saved_settings = await db.user_settings.find_one({"user_id": user_id})
    eff_settings = resolve_wellness_settings(profile, saved_settings)

    intake_docs = await db.food_intake.find({"user_id": user_id}).sort("created_at", -1).limit(300).to_list(length=300)
    today_intake = [d for d in intake_docs if d.get("intake_date") == target_date]

    meal_breakdown: Dict[str, Dict[str, float]] = {}
    for slot in ("breakfast", "lunch", "dinner", "snack"):
        slot_docs = [d for d in today_intake if d.get("meal_type") == slot]
        meal_breakdown[slot] = {
            "calories": round(sum(float(x.get("calories_consumed") or 0) for x in slot_docs), 1),
            "protein_g": round(sum(float(x.get("protein_g") or 0) for x in slot_docs), 1),
            "carbohydrates_g": round(sum(float(x.get("carbohydrates_g") or 0) for x in slot_docs), 1),
            "fats_g": round(sum(float(x.get("fats_g") or 0) for x in slot_docs), 1),
            "count": len(slot_docs),
        }

    total_cal = round(sum(float(d.get("calories_consumed") or 0) for d in today_intake), 1)
    total_prot = round(sum(float(d.get("protein_g") or 0) for d in today_intake), 1)
    total_carbs = round(sum(float(d.get("carbohydrates_g") or 0) for d in today_intake), 1)
    total_fats = round(sum(float(d.get("fats_g") or 0) for d in today_intake), 1)
    total_fiber = round(sum(float(d.get("fiber_g") or 0) for d in today_intake), 1)

    water_docs = await db.water_logs.find({"user_id": user_id}).sort("intake_date", -1).limit(60).to_list(length=60)
    today_water = next((w for w in water_docs if w.get("intake_date") == target_date), None) or {}
    glass_size = int(today_water.get("glass_size_ml") or 250)
    ml_consumed = int(today_water.get("ml_consumed") or 0)
    water_goal = int(today_water.get("goal_ml") or eff_settings["water_goal_ml"])

    activity_docs = await db.activity_logs.find({"user_id": user_id}).sort("created_at", -1).limit(120).to_list(length=120)
    today_activity = [a for a in activity_docs if a.get("activity_date") == target_date]
    total_steps = sum(int(a.get("steps") or 0) for a in today_activity)
    total_burned = round(sum(float(a.get("calories_burned") or 0) for a in today_activity), 1)
    total_mins = sum(int(a.get("duration_minutes") or 0) for a in today_activity)
    total_dist = round(sum(float(a.get("distance_km") or 0) for a in today_activity), 2)

    weight_docs = await db.weight_logs.find({"user_id": user_id}).sort("recorded_date", 1).limit(120).to_list(length=120)
    serialized_weights = [_serialize_weight(w) for w in weight_docs]
    current_weight = (
        serialized_weights[-1]["weight_kg"]
        if serialized_weights
        else profile.get("weight_kg")
    )
    height_cm = profile.get("height_cm")
    bmi = (
        round(current_weight / ((height_cm / 100.0) ** 2), 1)
        if current_weight and height_cm and height_cm > 0
        else profile.get("bmi")
    )
    weekly_change = (
        round(serialized_weights[-1]["weight_kg"] - serialized_weights[max(0, len(serialized_weights) - 2)]["weight_kg"], 1)
        if len(serialized_weights) >= 2
        else 0.0
    )

    plan_docs = await db.diet_plans.find({"user_id": user_id}).sort("created_at", -1).limit(10).to_list(length=10)
    latest_plan = plan_docs[0] if plan_docs else None

    notifs = await _ensure_starter_notifications(db, user_id)
    unread_count = sum(1 for n in notifs if not n.get("is_read", False))

    return {
        "date": target_date,
        "macros": {
            "calories": total_cal,
            "calorie_goal": eff_settings["calorie_goal"],
            "remaining_calories": round(eff_settings["calorie_goal"] - total_cal, 1),
            "protein_g": total_prot,
            "protein_goal_g": eff_settings["protein_goal_g"],
            "carbohydrates_g": total_carbs,
            "carbs_goal_g": eff_settings["carbs_goal_g"],
            "fats_g": total_fats,
            "fats_goal_g": eff_settings["fats_goal_g"],
            "fiber_g": total_fiber,
            "fiber_goal_g": eff_settings["fiber_goal_g"],
            "meal_breakdown": meal_breakdown,
        },
        "water": {
            "date": target_date,
            "ml_consumed": ml_consumed,
            "goal_ml": water_goal,
            "glass_size_ml": glass_size,
            "glasses_consumed": round(ml_consumed / max(1, glass_size), 1),
            "glasses_goal": max(1, round(water_goal / max(1, glass_size))),
            "reminders_enabled": bool(today_water.get("reminders_enabled", eff_settings["water_alerts"])),
            "reminder_interval_min": int(today_water.get("reminder_interval_min") or eff_settings["reminder_frequency_min"]),
            "logs": today_water.get("logs", []),
        },
        "fitness": {
            "steps": total_steps,
            "steps_goal": eff_settings["steps_goal"],
            "calories_burned": total_burned,
            "active_minutes": total_mins,
            "distance_km": total_dist,
            "entries": [_serialize_activity(a) for a in activity_docs[:25]],
        },
        "weight": {
            "current_weight_kg": current_weight,
            "target_weight_kg": eff_settings["target_weight_kg"],
            "height_cm": height_cm,
            "bmi": bmi,
            "bmi_category": classify_bmi(bmi),
            "weekly_change_kg": weekly_change,
            "history": serialized_weights,
        },
        "analytics_7d": build_analytics_series(intake_docs, water_docs, activity_docs, latest_plan, days=7),
        "analytics_30d": build_analytics_series(intake_docs, water_docs, activity_docs, latest_plan, days=30),
        "settings": eff_settings,
        "unread_notifications": unread_count,
    }


@router.get("/overview")
async def get_wellness_overview(current_user: dict = Depends(get_current_user)):
    """Return aggregated metrics for Macronutrients, Water, Fitness, Weight, Analytics, and Settings."""
    db = get_database()
    user_id = str(current_user["_id"])
    return await _compute_overview(db, user_id, today_iso())


@router.post("/water/log")
async def update_water_intake(
    payload: WaterLogUpdate,
    current_user: dict = Depends(get_current_user),
):
    """Log or adjust daily water intake and hydration goal/reminder settings."""
    db = get_database()
    user_id = str(current_user["_id"])
    target_date = (payload.intake_date or today_iso()).strip()
    now = datetime.now(timezone.utc)

    profile = await db.health_profiles.find_one({"user_id": user_id}) or {}
    saved_settings = await db.user_settings.find_one({"user_id": user_id})
    eff_settings = resolve_wellness_settings(profile, saved_settings)

    existing = await db.water_logs.find_one({"user_id": user_id, "intake_date": target_date}) or {}
    prev_ml = int(existing.get("ml_consumed") or 0)
    new_ml = max(0, prev_ml + payload.ml_delta)
    goal_ml = int(payload.goal_ml or existing.get("goal_ml") or eff_settings["water_goal_ml"])
    glass_size = int(payload.glass_size_ml or existing.get("glass_size_ml") or 250)
    reminders_enabled = (
        payload.reminders_enabled
        if payload.reminders_enabled is not None
        else bool(existing.get("reminders_enabled", eff_settings["water_alerts"]))
    )
    interval_min = int(
        payload.reminder_interval_min
        or existing.get("reminder_interval_min")
        or eff_settings["reminder_frequency_min"]
    )

    logs = list(existing.get("logs") or [])
    if payload.ml_delta != 0:
        logs.insert(
            0,
            {
                "amount_ml": payload.ml_delta,
                "time": now.strftime("%I:%M %p"),
                "note": payload.note or ("Hydration logged" if payload.ml_delta > 0 else "Adjusted intake"),
            },
        )
        logs = logs[:20]

    await db.water_logs.update_one(
        {"user_id": user_id, "intake_date": target_date},
        {
            "$set": {
                "user_id": user_id,
                "intake_date": target_date,
                "ml_consumed": new_ml,
                "goal_ml": goal_ml,
                "glass_size_ml": glass_size,
                "reminders_enabled": reminders_enabled,
                "reminder_interval_min": interval_min,
                "logs": logs,
                "updated_at": now,
            }
        },
        upsert=True,
    )

    overview = await _compute_overview(db, user_id, target_date)
    return {
        "message": f"Water intake updated ({new_ml} / {goal_ml} ml).",
        "water": overview["water"],
        "analytics_7d": overview["analytics_7d"],
    }


@router.get("/fitness")
async def list_fitness_logs(current_user: dict = Depends(get_current_user)):
    """Return the user's logged workouts, steps, and daily activity summary."""
    db = get_database()
    user_id = str(current_user["_id"])
    overview = await _compute_overview(db, user_id, today_iso())
    return {"fitness": overview["fitness"], "analytics_7d": overview["analytics_7d"]}


@router.post("/fitness", status_code=status.HTTP_201_CREATED)
async def create_fitness_log(
    payload: ActivityLogCreate,
    current_user: dict = Depends(get_current_user),
):
    """Log an exercise session, duration, steps, and burned calories."""
    db = get_database()
    user_id = str(current_user["_id"])
    now = datetime.now(timezone.utc)
    activity_date = (payload.activity_date or today_iso()).strip()

    profile = await db.health_profiles.find_one({"user_id": user_id}) or {}
    computed = estimate_activity_metrics(
        workout_type=payload.workout_type,
        duration_minutes=payload.duration_minutes,
        steps=payload.steps,
        calories_burned=payload.calories_burned,
        distance_km=payload.distance_km,
        weight_kg=profile.get("weight_kg"),
    )

    doc = {
        "user_id": user_id,
        "workout_type": payload.workout_type,
        "duration_minutes": payload.duration_minutes,
        "steps": computed["steps"],
        "calories_burned": computed["calories_burned"],
        "distance_km": computed["distance_km"],
        "activity_date": activity_date,
        "notes": payload.notes.strip(),
        "created_at": now,
    }
    res = await db.activity_logs.insert_one(doc)
    doc["_id"] = res.inserted_id

    overview = await _compute_overview(db, user_id, today_iso())
    return {
        "message": f"Logged {payload.duration_minutes} mins of {payload.workout_type} ({computed['calories_burned']} kcal burned).",
        "entry": _serialize_activity(doc),
        "fitness": overview["fitness"],
        "analytics_7d": overview["analytics_7d"],
    }


@router.delete("/fitness/{entry_id}")
async def delete_fitness_log(entry_id: str, current_user: dict = Depends(get_current_user)):
    """Delete an activity log owned by the authenticated user."""
    if not ObjectId.is_valid(entry_id):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid activity ID.")
    db = get_database()
    user_id = str(current_user["_id"])
    res = await db.activity_logs.delete_one({"_id": ObjectId(entry_id), "user_id": user_id})
    if res.deleted_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Activity record not found.")
    overview = await _compute_overview(db, user_id, today_iso())
    return {"message": "Activity record deleted.", "fitness": overview["fitness"], "analytics_7d": overview["analytics_7d"]}


@router.get("/weight")
async def list_weight_history(current_user: dict = Depends(get_current_user)):
    """Return the user's weight check-in history, BMI, and target goal."""
    db = get_database()
    user_id = str(current_user["_id"])
    overview = await _compute_overview(db, user_id, today_iso())
    return {"weight": overview["weight"]}


@router.post("/weight", status_code=status.HTTP_201_CREATED)
async def log_weight_reading(
    payload: WeightLogCreate,
    current_user: dict = Depends(get_current_user),
):
    """Log a body weight check-in, update profile BMI, and save optional target weight."""
    db = get_database()
    user_id = str(current_user["_id"])
    now = datetime.now(timezone.utc)
    recorded_date = (payload.recorded_date or today_iso()).strip()

    profile = await db.health_profiles.find_one({"user_id": user_id}) or {}
    height_cm = payload.height_cm or profile.get("height_cm")
    bmi = round(payload.weight_kg / ((height_cm / 100.0) ** 2), 1) if height_cm and height_cm > 0 else profile.get("bmi")

    await db.health_profiles.update_one(
        {"user_id": user_id},
        {
            "$set": {
                "user_id": user_id,
                "weight_kg": round(payload.weight_kg, 1),
                "height_cm": height_cm,
                "bmi": bmi,
                "updated_at": now,
            }
        },
        upsert=True,
    )

    if payload.target_weight_kg is not None:
        await db.user_settings.update_one(
            {"user_id": user_id},
            {"$set": {"user_id": user_id, "target_weight_kg": round(payload.target_weight_kg, 1), "updated_at": now}},
            upsert=True,
        )

    doc = {
        "user_id": user_id,
        "weight_kg": round(payload.weight_kg, 1),
        "bmi": bmi,
        "recorded_date": recorded_date,
        "note": payload.note.strip(),
        "created_at": now,
    }
    res = await db.weight_logs.insert_one(doc)
    doc["_id"] = res.inserted_id

    overview = await _compute_overview(db, user_id, today_iso())
    return {
        "message": f"Weight logged: {doc['weight_kg']} kg (BMI {bmi or '-'}).",
        "entry": _serialize_weight(doc),
        "weight": overview["weight"],
    }


@router.delete("/weight/{entry_id}")
async def delete_weight_reading(entry_id: str, current_user: dict = Depends(get_current_user)):
    """Delete a weight check-in record owned by the authenticated user."""
    if not ObjectId.is_valid(entry_id):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid weight entry ID.")
    db = get_database()
    user_id = str(current_user["_id"])
    res = await db.weight_logs.delete_one({"_id": ObjectId(entry_id), "user_id": user_id})
    if res.deleted_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Weight record not found.")
    overview = await _compute_overview(db, user_id, today_iso())
    return {"message": "Weight record deleted.", "weight": overview["weight"]}


@router.get("/grocery")
async def list_grocery_items(current_user: dict = Depends(get_current_user)):
    """List the user's smart categorized grocery checklist items."""
    db = get_database()
    user_id = str(current_user["_id"])
    docs = await db.grocery_items.find({"user_id": user_id}).sort("created_at", -1).limit(150).to_list(length=150)
    return {"items": [_serialize_grocery(d) for d in docs]}


@router.post("/grocery", status_code=status.HTTP_201_CREATED)
async def add_grocery_item(
    payload: GroceryItemCreate,
    current_user: dict = Depends(get_current_user),
):
    """Add an item to the user's categorized grocery list."""
    db = get_database()
    user_id = str(current_user["_id"])
    now = datetime.now(timezone.utc)
    doc = {
        "user_id": user_id,
        "name": payload.name.strip(),
        "category": payload.category,
        "quantity": payload.quantity.strip(),
        "estimated_price": round(float(payload.estimated_price), 2),
        "checked": False,
        "source": "Manual",
        "created_at": now,
    }
    res = await db.grocery_items.insert_one(doc)
    doc["_id"] = res.inserted_id
    docs = await db.grocery_items.find({"user_id": user_id}).sort("created_at", -1).limit(150).to_list(length=150)
    return {"message": f"Added '{doc['name']}' to Smart Grocery List.", "item": _serialize_grocery(doc), "items": [_serialize_grocery(d) for d in docs]}


@router.post("/grocery/from-plan")
async def generate_groceries_from_active_plan(current_user: dict = Depends(get_current_user)):
    """Derive categorized grocery items from the user's latest AI diet plan and save non-duplicates."""
    db = get_database()
    user_id = str(current_user["_id"])
    now = datetime.now(timezone.utc)

    profile = await db.health_profiles.find_one({"user_id": user_id}) or {}
    plans = await db.diet_plans.find({"user_id": user_id}).sort("created_at", -1).limit(1).to_list(length=1)
    latest_plan = plans[0] if plans else None

    suggestions = extract_groceries_from_plan(
        latest_plan,
        dietary_preference=profile.get("dietary_preference", "Vegetarian"),
    )
    existing = await db.grocery_items.find({"user_id": user_id}).limit(200).to_list(length=200)
    existing_names = {str(d.get("name", "")).strip().lower() for d in existing}

    added = 0
    for item in suggestions:
        if item["name"].strip().lower() not in existing_names:
            doc = {"user_id": user_id, **item, "created_at": now}
            await db.grocery_items.insert_one(doc)
            added += 1

    docs = await db.grocery_items.find({"user_id": user_id}).sort("created_at", -1).limit(150).to_list(length=150)
    return {
        "message": f"Added {added} grocery items from your meal plan." if added else "Your grocery list already contains these meal plan items.",
        "added_count": added,
        "items": [_serialize_grocery(d) for d in docs],
    }


@router.patch("/grocery/{item_id}")
async def toggle_grocery_item(
    item_id: str,
    payload: GroceryItemToggle,
    current_user: dict = Depends(get_current_user),
):
    """Toggle or set completion status on a grocery checklist item."""
    if not ObjectId.is_valid(item_id):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid grocery item ID.")
    db = get_database()
    user_id = str(current_user["_id"])
    doc = await db.grocery_items.find_one({"_id": ObjectId(item_id), "user_id": user_id})
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Grocery item not found.")

    next_checked = not bool(doc.get("checked", False)) if payload.checked is None else bool(payload.checked)
    await db.grocery_items.update_one({"_id": ObjectId(item_id)}, {"$set": {"checked": next_checked}})
    docs = await db.grocery_items.find({"user_id": user_id}).sort("created_at", -1).limit(150).to_list(length=150)
    return {"items": [_serialize_grocery(d) for d in docs]}


@router.delete("/grocery/clear-checked")
async def clear_checked_groceries(current_user: dict = Depends(get_current_user)):
    """Remove all purchased (checked) grocery items for the user."""
    db = get_database()
    user_id = str(current_user["_id"])
    res = await db.grocery_items.delete_many({"user_id": user_id, "checked": True})
    docs = await db.grocery_items.find({"user_id": user_id}).sort("created_at", -1).limit(150).to_list(length=150)
    return {"message": f"Cleared {res.deleted_count} purchased item(s).", "items": [_serialize_grocery(d) for d in docs]}


@router.delete("/grocery/{item_id}")
async def delete_grocery_item(item_id: str, current_user: dict = Depends(get_current_user)):
    """Delete a grocery item owned by the user."""
    if not ObjectId.is_valid(item_id):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid grocery item ID.")
    db = get_database()
    user_id = str(current_user["_id"])
    res = await db.grocery_items.delete_one({"_id": ObjectId(item_id), "user_id": user_id})
    if res.deleted_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Grocery item not found.")
    docs = await db.grocery_items.find({"user_id": user_id}).sort("created_at", -1).limit(150).to_list(length=150)
    return {"items": [_serialize_grocery(d) for d in docs]}


@router.get("/notifications")
async def list_notifications(current_user: dict = Depends(get_current_user)):
    """Return user alerts for meals, hydration, activity, and goal updates."""
    db = get_database()
    user_id = str(current_user["_id"])
    docs = await _ensure_starter_notifications(db, user_id)
    serialized = [_serialize_notification(d) for d in docs]
    unread = sum(1 for n in serialized if not n["is_read"])
    return {"notifications": serialized, "unread_count": unread}


@router.post("/notifications/sync")
async def sync_smart_notifications(current_user: dict = Depends(get_current_user)):
    """Generate fresh contextual alerts based on today's water, step, and meal check-in state."""
    db = get_database()
    user_id = str(current_user["_id"])
    overview = await _compute_overview(db, user_id, today_iso())
    existing = await _ensure_starter_notifications(db, user_id)
    existing_keys = {d.get("system_key") for d in existing if d.get("system_key")}
    today = today_iso()
    now = datetime.now(timezone.utc)

    candidates = []
    water = overview["water"]
    if water["ml_consumed"] < water["goal_ml"] * 0.5:
        candidates.append(
            {
                "category": "water",
                "title": "Hydration Behind Target",
                "message": f"You are at {water['ml_consumed']} ml of {water['goal_ml']} ml today. Drink a glass now.",
                "scheduled_time": "Now",
                "system_key": f"water_low_{today}",
            }
        )
    else:
        candidates.append(
            {
                "category": "goal",
                "title": "Great Hydration Pace",
                "message": f"You have logged {water['ml_consumed']} ml ({water['glasses_consumed']} glasses) today.",
                "scheduled_time": "Today",
                "system_key": f"water_good_{today}",
            }
        )

    fitness = overview["fitness"]
    if fitness["steps"] < fitness["steps_goal"]:
        remaining_steps = fitness["steps_goal"] - fitness["steps"]
        candidates.append(
            {
                "category": "activity",
                "title": "Daily Step Goal Progress",
                "message": f"{remaining_steps:,} steps left to reach your {fitness['steps_goal']:,} daily step goal.",
                "scheduled_time": "Today",
                "system_key": f"steps_update_{today}",
            }
        )

    for item in candidates:
        if item["system_key"] not in existing_keys:
            await db.notifications.insert_one({"user_id": user_id, "is_read": False, "created_at": now, **item})

    docs = await db.notifications.find({"user_id": user_id}).sort("created_at", -1).limit(50).to_list(length=50)
    serialized = [_serialize_notification(d) for d in docs]
    return {
        "message": "Smart notifications refreshed.",
        "notifications": serialized,
        "unread_count": sum(1 for n in serialized if not n["is_read"]),
    }


@router.post("/notifications/mark-all-read")
async def mark_all_notifications_read(current_user: dict = Depends(get_current_user)):
    """Mark every notification for the user as read."""
    db = get_database()
    user_id = str(current_user["_id"])
    docs = await db.notifications.find({"user_id": user_id}).limit(100).to_list(length=100)
    for d in docs:
        if not d.get("is_read"):
            await db.notifications.update_one({"_id": d["_id"]}, {"$set": {"is_read": True}})
    refreshed = await db.notifications.find({"user_id": user_id}).sort("created_at", -1).limit(50).to_list(length=50)
    return {"notifications": [_serialize_notification(d) for d in refreshed], "unread_count": 0}


@router.patch("/notifications/{notif_id}")
async def toggle_notification_read(notif_id: str, current_user: dict = Depends(get_current_user)):
    """Mark a notification as read/unread."""
    if not ObjectId.is_valid(notif_id):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid notification ID.")
    db = get_database()
    user_id = str(current_user["_id"])
    doc = await db.notifications.find_one({"_id": ObjectId(notif_id), "user_id": user_id})
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found.")
    await db.notifications.update_one({"_id": ObjectId(notif_id)}, {"$set": {"is_read": not bool(doc.get("is_read", False))}})
    docs = await db.notifications.find({"user_id": user_id}).sort("created_at", -1).limit(50).to_list(length=50)
    serialized = [_serialize_notification(d) for d in docs]
    return {"notifications": serialized, "unread_count": sum(1 for n in serialized if not n["is_read"])}


@router.delete("/notifications/{notif_id}")
async def delete_notification(notif_id: str, current_user: dict = Depends(get_current_user)):
    """Dismiss a notification."""
    if not ObjectId.is_valid(notif_id):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid notification ID.")
    db = get_database()
    user_id = str(current_user["_id"])
    res = await db.notifications.delete_one({"_id": ObjectId(notif_id), "user_id": user_id})
    if res.deleted_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found.")
    docs = await db.notifications.find({"user_id": user_id}).sort("created_at", -1).limit(50).to_list(length=50)
    serialized = [_serialize_notification(d) for d in docs]
    return {"notifications": serialized, "unread_count": sum(1 for n in serialized if not n["is_read"])}


@router.get("/settings")
async def get_wellness_settings(current_user: dict = Depends(get_current_user)):
    """Fetch user's nutrition, hydration, activity, weight, and notification preferences."""
    db = get_database()
    user_id = str(current_user["_id"])
    profile = await db.health_profiles.find_one({"user_id": user_id}) or {}
    saved = await db.user_settings.find_one({"user_id": user_id})
    return {"settings": resolve_wellness_settings(profile, saved)}


@router.put("/settings")
async def update_wellness_settings(
    payload: NotificationPreferencePayload,
    current_user: dict = Depends(get_current_user),
):
    """Save nutrition targets, hydration/step goals, target weight, and alert toggles."""
    db = get_database()
    user_id = str(current_user["_id"])
    now = datetime.now(timezone.utc)
    updates = {k: v for k, v in payload.model_dump().items() if v is not None}
    updates["user_id"] = user_id
    updates["updated_at"] = now

    await db.user_settings.update_one({"user_id": user_id}, {"$set": updates}, upsert=True)
    if payload.calorie_goal is not None:
        await db.health_profiles.update_one(
            {"user_id": user_id},
            {"$set": {"user_id": user_id, "calorie_goal": payload.calorie_goal, "updated_at": now}},
            upsert=True,
        )

    overview = await _compute_overview(db, user_id, today_iso())
    return {
        "message": "Wellness goals and notification settings saved.",
        "settings": overview["settings"],
        "overview": overview,
    }


@router.get("/report/pdf")
async def download_wellness_report_pdf(current_user: dict = Depends(get_current_user)):
    """Export a comprehensive PDF summary report covering Nutrition, Hydration, Fitness, Weight, and Diet Plan Adherence."""
    db = get_database()
    user_id = str(current_user["_id"])
    overview = await _compute_overview(db, user_id, today_iso())
    plans = await db.diet_plans.find({"user_id": user_id}).sort("created_at", -1).limit(1).to_list(length=1)
    latest_plan = plans[0] if plans else None
    user_name = current_user.get("full_name") or current_user.get("username") or "NutriWise User"

    pdf_bytes = generate_wellness_report_pdf(overview, user_name, latest_plan)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="nutriwise-wellness-report-{today_iso()}.pdf"'},
    )


@router.get("/report/csv")
async def download_wellness_report_csv(current_user: dict = Depends(get_current_user)):
    """Export a 30-day nutrition, water, and activity log CSV spreadsheet."""
    db = get_database()
    user_id = str(current_user["_id"])
    overview = await _compute_overview(db, user_id, today_iso())
    csv_text = generate_wellness_report_csv(overview)
    return Response(
        content=csv_text.encode("utf-8"),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="nutriwise-progress-{today_iso()}.csv"'},
    )


async def send_daily_alert_for_user(db, user_doc: Dict[str, Any]) -> str:
    """Build today's overview + alerts and send the Daily Alert digest email to a user."""
    user_id = str(user_doc["_id"])
    recipient = (user_doc.get("email") or "").strip()
    if not recipient:
        raise EmailDeliveryConfigError("User does not have an email address.")

    today = today_iso()
    overview = await _compute_overview(db, user_id, today)
    plans = await db.diet_plans.find({"user_id": user_id}).sort("created_at", -1).limit(1).to_list(length=1)
    latest_plan = plans[0] if plans else None

    existing = await _ensure_starter_notifications(db, user_id)
    unread_or_active = [n for n in existing if not n.get("is_read", False)] or existing[:4]

    user_name = user_doc.get("full_name") or user_doc.get("username") or "NutriWise Member"
    pdf_bytes = generate_diet_plan_pdf(latest_plan, user_name) if latest_plan else None
    await send_daily_alert_email(
        recipient=recipient,
        user_name=user_name,
        overview=overview,
        latest_plan=latest_plan,
        unread_alerts=unread_or_active,
        pdf_bytes=pdf_bytes,
    )

    now = datetime.now(timezone.utc)
    await db.user_settings.update_one(
        {"user_id": user_id},
        {"$set": {"user_id": user_id, "last_alert_email_date": today, "updated_at": now}},
        upsert=True,
    )
    return recipient


async def run_due_daily_alert_emails(db) -> int:
    """Background sweep: send today's daily alert email to opted-in verified users when due."""
    now_local = datetime.now()
    hhmm = now_local.strftime("%H:%M")
    today = today_iso()
    users = await db.users.find({"role": "user"}).to_list(length=500)
    sent_count = 0

    for u in users:
        if u.get("email_verified") is False:
            continue
        uid = str(u["_id"])
        saved = await db.user_settings.find_one({"user_id": uid}) or {}
        if not bool(saved.get("email_daily_alerts", True)):
            continue
        if saved.get("last_alert_email_date") == today:
            continue
        target_hhmm = str(saved.get("daily_alert_time") or "08:00")
        if hhmm < target_hhmm:
            continue
        try:
            await send_daily_alert_for_user(db, u)
            sent_count += 1
        except Exception as exc:
            logger.warning("Scheduled daily alert email failed for user %s: %s", uid, exc)
            continue
    return sent_count


@router.post("/alerts/send-email")
async def send_daily_alert_to_my_email(current_user: dict = Depends(get_current_user)):
    """Email today's Daily Nutrition, Meal Plan & Hydration Alert summary to the signed-in user."""
    db = get_database()
    try:
        recipient = await send_daily_alert_for_user(db, current_user)
    except EmailDeliveryConfigError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except EmailDeliveryError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc

    return {
        "message": f"Daily nutrition & meal alert sent to {mask_email(recipient)}.",
        "email": mask_email(recipient),
    }
