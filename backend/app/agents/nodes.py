from app.database.mongodb import get_database
from app.agents.safety import filter_safe_foods


async def retrieve_profile(state):
    """Load the user's health profile from MongoDB."""
    db = get_database()
    profile = await db.health_profiles.find_one({"user_id": state["user_id"]})
    return {"profile": profile or {}}


async def retrieve_foods(state):
    """Fetch active food records from MongoDB."""
    db = get_database()
    cursor = db.foods.find({"is_active": True}).limit(100)
    foods = await cursor.to_list(length=100)
    for food in foods:
        food["_id"] = str(food["_id"])
    return {"foods": foods}


async def analyze_nutrition(state):
    """Extract key nutritional metrics for retrieved foods."""
    foods = state.get("foods", [])
    analysis = []
    for food in foods:
        nutrition = food.get("nutrition_per_100g", {})
        analysis.append(
            {
                "food_id": food["_id"],
                "food_name": food["food_name"],
                "calories": nutrition.get("calories"),
                "protein": nutrition.get("protein"),
                "fiber": nutrition.get("fiber"),
            }
        )
    return {"analysis": analysis}


async def safety_check(state):
    """Apply deterministic allergy screening to retrieved foods."""
    profile = state.get("profile", {})
    foods = state.get("foods", [])
    eligible = filter_safe_foods(foods, profile)
    return {"eligible_foods": eligible}
