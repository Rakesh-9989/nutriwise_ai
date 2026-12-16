from pymongo import ASCENDING, DESCENDING, TEXT


async def ensure_indexes(db):
    """Create the recommended MongoDB indexes for core NutriWise collections."""
    await db.users.create_index([("email", ASCENDING)], unique=True)
    await db.users.create_index(
        [("username_lower", ASCENDING)],
        unique=True,
        partialFilterExpression={"username_lower": {"$type": "string"}},
    )
    await db.health_profiles.create_index([("user_id", ASCENDING)], unique=True)
    await db.prescriptions.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
    await db.diet_plans.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
    await db.chat_messages.create_index([("user_id", ASCENDING), ("created_at", ASCENDING)])
    await db.prescription_errors.create_index([("created_at", DESCENDING)])
    await db.foods.create_index([("food_name", TEXT)])
    await db.recommendations.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
    await db.food_intake.create_index([("user_id", ASCENDING), ("intake_date", DESCENDING)])
    await db.meal_plans.create_index([("user_id", ASCENDING), ("plan_date", ASCENDING)])
