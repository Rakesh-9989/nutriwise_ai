from fastapi import APIRouter
from app.api.v1.endpoints import (
    admin,
    auth,
    chat,
    content,
    diet_plans,
    food_intake,
    foods,
    organ_health,
    prescriptions,
    profiles,
    recommendations,
    users,
    wellness,
)

api_router = APIRouter()
api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(users.router, prefix="/users", tags=["Users"])
api_router.include_router(profiles.router, prefix="/profiles", tags=["Health Profiles"])
api_router.include_router(prescriptions.router, prefix="/prescriptions", tags=["Prescriptions"])
api_router.include_router(diet_plans.router, prefix="/diet-plans", tags=["Diet Plans"])
api_router.include_router(chat.router, prefix="/chat", tags=["AI Doubt Chat"])
api_router.include_router(organ_health.router, prefix="/organ-health", tags=["Organ Health"])
api_router.include_router(food_intake.router, prefix="/food-intake", tags=["Food Intake"])
api_router.include_router(content.router, prefix="/content", tags=["Website Content"])
api_router.include_router(admin.router, prefix="/admin", tags=["Admin"])
api_router.include_router(foods.router, prefix="/foods", tags=["Foods"])
api_router.include_router(
    recommendations.router,
    prefix="/recommendations",
    tags=["Recommendations"],
)
api_router.include_router(wellness.router, prefix="/wellness", tags=["Wellness & Tracking"])
