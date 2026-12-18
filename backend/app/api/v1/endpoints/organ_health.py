import re
from fastapi import APIRouter, Query
from app.database.mongodb import get_database

router = APIRouter()


@router.get("/")
async def list_organ_health(search: str = Query(default="", max_length=100)):
    """Return organ health descriptions, key nutrients, and associated foods."""
    db = get_database()
    query = {}
    if search.strip():
        escaped = re.escape(search.strip())
        query = {"organ_name": {"$regex": escaped, "$options": "i"}}

    cursor = db.organ_health.find(query).sort("organ_name", 1).limit(50)
    docs = await cursor.to_list(length=50)
    organs = []
    for doc in docs:
        organs.append(
            {
                "id": str(doc["_id"]),
                "organ_name": doc.get("organ_name", ""),
                "description": doc.get("description", ""),
                "key_nutrients": doc.get("key_nutrients", []),
                "recommended_foods": doc.get("recommended_foods", []),
                "foods_to_limit": doc.get("foods_to_limit", []),
            }
        )
    return {"count": len(organs), "organs": organs}
