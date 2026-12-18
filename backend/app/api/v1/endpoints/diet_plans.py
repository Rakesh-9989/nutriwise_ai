from datetime import datetime, timezone
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Response, status
from app.agents.diet_agent import adapt_plan_on_checkin_async, diet_agent_graph
from app.core.dependencies import get_current_user
from app.database.mongodb import get_database
from app.repositories.otp_repository import mask_email
from app.schemas.health import DailyCheckinRequest, DietPlanGenerateRequest
from app.services.diet_planner import generate_diet_plan_pdf
from app.services.email_service import (
    EmailDeliveryConfigError,
    EmailDeliveryError,
    send_diet_plan_email,
)


async def send_diet_plan_for_user(
    db,
    user_doc: dict,
    plan_doc: dict,
    *,
    respect_auto_setting: bool = False,
    raise_on_error: bool = False,
) -> tuple[bool, str]:
    """Build PDF attachment and email a diet plan summary to the target user's email."""
    recipient_email = (user_doc.get("email") or "").strip()
    if not recipient_email:
        if raise_on_error:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No verified email address found on this user account.",
            )
        return False, "No verified email address found."

    if respect_auto_setting:
        settings_col = getattr(db, "user_settings", None)
        user_settings = (
            await settings_col.find_one({"user_id": str(user_doc["_id"])})
            if settings_col is not None
            else None
        )
        if not bool((user_settings or {}).get("email_diet_plan_on_generate", True)):
            return False, "skipped"

    user_name = (
        plan_doc.get("user_name")
        or user_doc.get("full_name")
        or user_doc.get("username")
        or "NutriWise User"
    )
    pdf_bytes = generate_diet_plan_pdf(plan_doc, user_name)

    try:
        await send_diet_plan_email(
            recipient=recipient_email,
            user_name=user_name,
            plan=plan_doc,
            pdf_bytes=pdf_bytes,
        )
        return True, f"Diet plan sent to {mask_email(recipient_email)}."
    except EmailDeliveryConfigError as exc:
        if raise_on_error:
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
        return False, str(exc)
    except (EmailDeliveryError, Exception) as exc:
        if raise_on_error:
            raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
        return False, str(exc)

router = APIRouter()


def _serialize_plan(doc: dict) -> dict:
    created = doc.get("created_at")
    return {
        "id": str(doc["_id"]),
        "user_id": doc.get("user_id"),
        "prescription_id": doc.get("prescription_id"),
        "duration_days": doc.get("duration_days"),
        "duration_mode": doc.get("duration_mode", "custom"),
        "user_requirement": doc.get("user_requirement", ""),
        "duration_reason": doc.get("duration_reason", ""),
        "agent_summary": doc.get("agent_summary", ""),
        "ai_generated": bool(doc.get("ai_generated", False)),
        "generation_source": doc.get("generation_source", "rule_based_fallback"),
        "dietary_preference": doc.get("dietary_preference"),
        "health_conditions": doc.get("health_conditions", []),
        "allergies": doc.get("allergies", []),
        "avoided_foods": doc.get("avoided_foods", []),
        "confirmed_prescription_diagnosis": doc.get("confirmed_prescription_diagnosis", ""),
        "recommended_foods": doc.get("recommended_foods", []),
        "foods_to_limit": doc.get("foods_to_limit", []),
        "water_intake_guidance": doc.get("water_intake_guidance", ""),
        "medical_risk_flags": doc.get("medical_risk_flags", []),
        "requires_professional_review": bool(doc.get("requires_professional_review", False)),
        "safety_disclaimer": doc.get("safety_disclaimer", ""),
        "adherence_summary": doc.get("adherence_summary", {}),
        "schedule": doc.get("schedule", []),
        "created_at": created.isoformat() if hasattr(created, "isoformat") else created,
    }


@router.get("/")
async def list_my_diet_plans(current_user: dict = Depends(get_current_user)):
    """Return previously generated diet plans for the authenticated user."""
    db = get_database()
    user_id = str(current_user["_id"])
    cursor = db.diet_plans.find({"user_id": user_id}).sort("created_at", -1).limit(20)
    docs = await cursor.to_list(length=20)
    return {"plans": [_serialize_plan(doc) for doc in docs]}


@router.post("/generate", status_code=status.HTTP_201_CREATED)
async def generate_diet_plan(
    payload: DietPlanGenerateRequest,
    current_user: dict = Depends(get_current_user),
):
    """Run the LangGraph Diet Agent to choose/validate duration and save a personalized meal plan."""
    db = get_database()
    user_id = str(current_user["_id"])
    profile = await db.health_profiles.find_one({"user_id": user_id}) or {
        "user_id": user_id,
        "health_conditions": [],
        "allergies": [],
        "avoided_foods": [],
        "dietary_preference": "Vegetarian",
    }

    existing_plans = await db.diet_plans.find({"user_id": user_id}).sort("created_at", -1).limit(50).to_list(length=50)
    plan_variant = len(existing_plans)
    avoid_repeat_names = []
    if existing_plans:
        latest_sched = existing_plans[0].get("schedule") or []
        if latest_sched:
            day0 = latest_sched[0]
            for slot in ("breakfast", "lunch", "dinner", "snack"):
                fname = (day0.get(slot) or {}).get("food_name")
                if fname:
                    avoid_repeat_names.append(fname)

    prescription = None
    if payload.prescription_id:
        if not ObjectId.is_valid(payload.prescription_id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid prescription ID.",
            )
        rx_doc = await db.prescriptions.find_one({"_id": ObjectId(payload.prescription_id)})
        if not rx_doc or rx_doc.get("user_id") != user_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Prescription not found.",
            )
        if not rx_doc.get("confirmed"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Please confirm the extracted prescription details before generating a diet plan.",
            )
        prescription = rx_doc

    foods_cursor = db.foods.find({"is_active": True}).limit(50)
    db_foods = await foods_cursor.to_list(length=50)

    agent_result = await diet_agent_graph.ainvoke(
        {
            "profile": profile,
            "prescription": prescription,
            "db_foods": db_foods,
            "duration_mode": payload.duration_mode,
            "requested_days": payload.duration_days,
            "user_requirement": payload.user_requirement,
            "plan_variant": plan_variant,
            "avoid_repeat_names": avoid_repeat_names,
            "selected_days": payload.duration_days or 14,
            "duration_reason": "",
            "agent_summary": "",
            "risk_flags": [],
            "plan_data": {},
        }
    )
    plan_data = agent_result["plan_data"]

    now = datetime.now(timezone.utc)
    plan_doc = {
        "user_id": user_id,
        "user_name": current_user.get("full_name", current_user.get("username", "User")),
        "prescription_id": payload.prescription_id,
        **plan_data,
        "adherence_summary": {
            "total_target_days": plan_data["duration_days"],
            "generated_days": len(plan_data.get("schedule", [])),
            "followed_days": 0,
            "missed_days": 0,
            "pending_days": plan_data["duration_days"],
            "adherence_percent": 0,
            "last_agent_message": (
                f"Day 1 of {plan_data['duration_days']} generated. Mark Day 1 as Followed or Did Not Follow to generate Day 2."
            ),
        },
        "created_at": now,
    }
    result = await db.diet_plans.insert_one(plan_doc)
    plan_doc["_id"] = result.inserted_id

    email_sent, email_status = await send_diet_plan_for_user(
        db, current_user, plan_doc, respect_auto_setting=True
    )

    return {
        "message": f"{plan_doc['duration_days']}-day diet plan generated by the NutriWise AI Agent.",
        "plan": _serialize_plan(plan_doc),
        "email_sent": email_sent,
        "email_status": email_status,
    }


@router.post("/{plan_id}/daily-checkin")
async def record_daily_checkin(
    plan_id: str,
    payload: DailyCheckinRequest,
    current_user: dict = Depends(get_current_user),
):
    """Record whether the user followed the diet on a given day and let the AI Agent adapt upcoming days if missed."""
    if not ObjectId.is_valid(plan_id):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid plan ID.")

    db = get_database()
    oid = ObjectId(plan_id)
    doc = await db.diet_plans.find_one({"_id": oid})
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Diet plan not found.")
    if doc.get("user_id") != str(current_user["_id"]):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")

    try:
        updated_fields = await adapt_plan_on_checkin_async(
            plan_doc=doc,
            day_number=payload.day,
            followed=payload.followed,
            reason=payload.reason,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    await db.diet_plans.update_one(
        {"_id": oid},
        {
            "$set": {
                "schedule": updated_fields["schedule"],
                "adherence_summary": updated_fields["adherence_summary"],
            }
        },
    )
    updated_doc = await db.diet_plans.find_one({"_id": oid})
    email_sent = False
    email_status = "skipped"
    if len(updated_fields.get("schedule", [])) > len(doc.get("schedule", [])):
        email_sent, email_status = await send_diet_plan_for_user(
            db, current_user, updated_doc, respect_auto_setting=True
        )
    return {
        "message": updated_fields["adaptation_message"],
        "plan": _serialize_plan(updated_doc),
        "email_sent": email_sent,
        "email_status": email_status,
    }


@router.get("/{plan_id}")
async def get_diet_plan_detail(
    plan_id: str,
    current_user: dict = Depends(get_current_user),
):
    """Fetch a single saved diet plan owned by the user (or accessible to admin)."""
    if not ObjectId.is_valid(plan_id):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid plan ID.")

    db = get_database()
    doc = await db.diet_plans.find_one({"_id": ObjectId(plan_id)})
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Diet plan not found.")

    if doc.get("user_id") != str(current_user["_id"]) and current_user.get("role") != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")

    return {"plan": _serialize_plan(doc)}


@router.get("/{plan_id}/pdf")
async def download_diet_plan_pdf(
    plan_id: str,
    current_user: dict = Depends(get_current_user),
):
    """Export a saved diet plan as a downloadable PDF document."""
    if not ObjectId.is_valid(plan_id):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid plan ID.")

    db = get_database()
    doc = await db.diet_plans.find_one({"_id": ObjectId(plan_id)})
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Diet plan not found.")

    if doc.get("user_id") != str(current_user["_id"]) and current_user.get("role") != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")

    pdf_bytes = generate_diet_plan_pdf(
        doc,
        doc.get("user_name") or current_user.get("full_name", "NutriWise User"),
    )
    filename = f"nutriwise-diet-plan-{doc.get('duration_days', 7)}days.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("/{plan_id}/send-email")
async def email_diet_plan_to_user(
    plan_id: str,
    current_user: dict = Depends(get_current_user),
):
    """Email the saved diet plan (with PDF attachment) to the authenticated user's email inbox."""
    if not ObjectId.is_valid(plan_id):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid plan ID.")

    db = get_database()
    doc = await db.diet_plans.find_one({"_id": ObjectId(plan_id)})
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Diet plan not found.")

    if doc.get("user_id") != str(current_user["_id"]) and current_user.get("role") != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")

    await send_diet_plan_for_user(db, current_user, doc, raise_on_error=True)
    recipient_email = (current_user.get("email") or "").strip()

    return {
        "message": f"Diet plan emailed to {mask_email(recipient_email)}.",
        "email": mask_email(recipient_email),
    }
