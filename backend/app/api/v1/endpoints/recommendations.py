from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.agents.graph import nutrition_graph

router = APIRouter()


class RecommendationRequest(BaseModel):
    """Request payload for generating starter food recommendations."""

    user_id: str


@router.post("/generate")
async def generate_recommendations(request: RecommendationRequest):
    """Execute the LangGraph nutrition recommendation workflow for a user."""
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
