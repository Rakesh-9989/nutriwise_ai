from datetime import datetime, timezone
from fastapi import APIRouter, Depends, status
from app.agents.chat_agent import answer_user_doubt
from app.core.dependencies import get_current_user
from app.database.mongodb import get_database
from app.schemas.health import ChatQuestionRequest

router = APIRouter()


def _serialize_message(doc: dict) -> dict:
    created = doc.get("created_at")
    return {
        "id": str(doc["_id"]),
        "role": doc.get("role", "user"),
        "message": doc.get("message", ""),
        "safety_flags": doc.get("safety_flags", []),
        "created_at": created.isoformat() if hasattr(created, "isoformat") else created,
    }


@router.get("/history")
async def get_chat_history(current_user: dict = Depends(get_current_user)):
    """Return saved AI chat board messages for the authenticated user."""
    db = get_database()
    user_id = str(current_user["_id"])
    cursor = db.chat_messages.find({"user_id": user_id}).sort("created_at", 1).limit(100)
    docs = await cursor.to_list(length=100)
    return {"messages": [_serialize_message(doc) for doc in docs]}


@router.post("/ask", status_code=status.HTTP_201_CREATED)
async def ask_doubt(
    payload: ChatQuestionRequest,
    current_user: dict = Depends(get_current_user),
):
    """Answer a user's nutrition or diet doubt using profile, prescription, and plan context."""
    db = get_database()
    user_id = str(current_user["_id"])
    question = payload.message.strip()

    profile = await db.health_profiles.find_one({"user_id": user_id}) or {}
    rx_cursor = (
        db.prescriptions.find({"user_id": user_id, "confirmed": True})
        .sort("created_at", -1)
        .limit(1)
    )
    rx_list = await rx_cursor.to_list(length=1)
    prescription = rx_list[0] if rx_list else None

    plan_cursor = (
        db.diet_plans.find({"user_id": user_id}).sort("created_at", -1).limit(1)
    )
    plan_list = await plan_cursor.to_list(length=1)
    latest_plan = plan_list[0] if plan_list else None

    foods_cursor = db.foods.find({"is_active": True}).limit(50)
    db_foods = await foods_cursor.to_list(length=50)

    ai_result = await answer_user_doubt(
        question=question,
        profile=profile,
        prescription=prescription,
        latest_plan=latest_plan,
        db_foods=db_foods,
    )

    now = datetime.now(timezone.utc)
    user_doc = {
        "user_id": user_id,
        "role": "user",
        "message": question,
        "safety_flags": [],
        "created_at": now,
    }
    user_ins = await db.chat_messages.insert_one(user_doc)
    user_doc["_id"] = user_ins.inserted_id

    assistant_doc = {
        "user_id": user_id,
        "role": "assistant",
        "message": ai_result["reply"],
        "safety_flags": ai_result["safety_flags"],
        "created_at": datetime.now(timezone.utc),
    }
    asst_ins = await db.chat_messages.insert_one(assistant_doc)
    assistant_doc["_id"] = asst_ins.inserted_id

    return {
        "user_message": _serialize_message(user_doc),
        "assistant_message": _serialize_message(assistant_doc),
    }


@router.delete("/history")
async def clear_chat_history(current_user: dict = Depends(get_current_user)):
    """Clear all saved chat board messages for the authenticated user."""
    db = get_database()
    user_id = str(current_user["_id"])
    await db.chat_messages.delete_many({"user_id": user_id})
    return {"message": "Chat history cleared."}
