from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from app.agents.graph import nutrition_graph
from app.core.dependencies import get_current_user
from app.database.mongodb import get_database

router = APIRouter()


class RecommendationRequest(BaseModel):
    """Request payload for generating starter food recommendations."""

    user_id: str


@router.post("/generate")
async def generate_recommendations(request: RecommendationRequest):
    """Execute the LangGraph nutrition recommendation workflow for a user ID."""
    try:
        result = await nutrition_graph.ainvoke(
            {
                "user_id": request.user_id,
                "profile": {},
                "foods": [],
                "analysis": [],
                "eligible_foods": [],
                "recommendations": [],
                "messages": [],
            }
        )
        return {
            "success": True,
            "recommendations": result["recommendations"],
        }
    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail="Recommendation generation failed",
        ) from error


@router.post("/generate-my")
async def generate_my_recommendations(current_user: dict = Depends(get_current_user)):
    """Generate personalized Include/Limit food recommendations for the logged-in user and save to MongoDB."""
    db = get_database()
    user_id = str(current_user["_id"])
    result = await nutrition_graph.ainvoke(
        {
            "user_id": user_id,
            "profile": {},
            "foods": [],
            "analysis": [],
            "eligible_foods": [],
            "recommendations": [],
            "messages": [],
        }
    )
    recs = result.get("recommendations", [])
    now = datetime.now(timezone.utc)
    if recs:
        await db.recommendations.delete_many({"user_id": user_id})
        docs = [
            {
                "user_id": user_id,
                "food_id": r["food_id"],
                "food_name": r["food_name"],
                "food_category": r.get("food_category", ""),
                "nutrition_per_100g": r.get("nutrition_per_100g", {}),
                "action": r.get("action", "include"),
                "suitability_score": r.get("suitability_score", 0.75),
                "reason": r.get("reason", ""),
                "created_at": now,
            }
            for r in recs
        ]
        await db.recommendations.insert_many(docs)

    return {
        "success": True,
        "include_foods": [r for r in recs if r.get("action") == "include"],
        "limit_foods": [r for r in recs if r.get("action") == "limit"],
        "recommendations": recs,
    }


@router.get("/")
async def get_my_recommendations(current_user: dict = Depends(get_current_user)):
    """Return previously saved personalized food recommendations for the authenticated user."""
    db = get_database()
    user_id = str(current_user["_id"])
    cursor = db.recommendations.find({"user_id": user_id}).sort("suitability_score", -1).limit(100)
    docs = await cursor.to_list(length=100)
    recs = []
    for d in docs:
        created = d.get("created_at")
        recs.append(
            {
                "id": str(d["_id"]),
                "food_id": d.get("food_id"),
                "food_name": d.get("food_name"),
                "food_category": d.get("food_category", ""),
                "nutrition_per_100g": d.get("nutrition_per_100g", {}),
                "action": d.get("action", "include"),
                "suitability_score": d.get("suitability_score", 0.75),
                "reason": d.get("reason", ""),
                "created_at": created.isoformat() if hasattr(created, "isoformat") else created,
            }
        )
    return {
        "include_foods": [r for r in recs if r.get("action") == "include"],
        "limit_foods": [r for r in recs if r.get("action") == "limit"],
        "recommendations": recs,
    }
