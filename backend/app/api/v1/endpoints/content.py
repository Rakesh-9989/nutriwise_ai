from fastapi import APIRouter
from app.database.mongodb import get_database

router = APIRouter()

DEFAULT_SITE_CONTENT = {
    "hero_badge": "NutriWise · AI Health & Diet Recommendation System",
    "hero_title": "Personalized Diet Plans Built Around Your Health",
    "hero_subtitle": (
        "Enter your health conditions and allergies, upload your doctor's prescription "
        "for OCR extraction and confirmation, and receive a safe 7, 14, or 30-day meal schedule."
    ),
    "about_summary": (
        "NutriWise combines verified nutrition data, OCR prescription reading with mandatory "
        "user confirmation, and medical-risk safety flags to generate practical daily meal plans."
    ),
    "health_tip": "Always consult your physician or registered dietitian before making major dietary changes.",
}


@router.get("/")
async def get_site_content():
    """Return dynamic homepage and about content managed by admins."""
    db = get_database()
    doc = await db.site_content.find_one({"key": "main"})
    if not doc:
        return {"content": DEFAULT_SITE_CONTENT}
    return {
        "content": {
            "hero_badge": doc.get("hero_badge", DEFAULT_SITE_CONTENT["hero_badge"]),
            "hero_title": doc.get("hero_title", DEFAULT_SITE_CONTENT["hero_title"]),
            "hero_subtitle": doc.get("hero_subtitle", DEFAULT_SITE_CONTENT["hero_subtitle"]),
            "about_summary": doc.get("about_summary", DEFAULT_SITE_CONTENT["about_summary"]),
            "health_tip": doc.get("health_tip", DEFAULT_SITE_CONTENT["health_tip"]),
        }
    }
