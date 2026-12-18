from pymongo import ASCENDING, DESCENDING, TEXT


async def ensure_indexes(db):
    """Create the recommended MongoDB indexes for core NutriWise collections."""
    await db.users.create_index([("email", ASCENDING)], unique=True)
    await db.users.create_index(
        [("username_lower", ASCENDING)],
        unique=True,
        partialFilterExpression={"username_lower": {"$type": "string"}},
    )
    await db.otp_codes.create_index([("email", ASCENDING), ("purpose", ASCENDING)])
    await db.health_profiles.create_index([("user_id", ASCENDING)], unique=True)
    await db.prescriptions.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
    await db.diet_plans.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
    await db.chat_messages.create_index([("user_id", ASCENDING), ("created_at", ASCENDING)])
    await db.prescription_errors.create_index([("created_at", DESCENDING)])
    await db.foods.create_index([("food_name", TEXT)])
    await db.organ_health.create_index([("organ_name", ASCENDING)], unique=True)
    await db.recommendations.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
    await db.food_intake.create_index([("user_id", ASCENDING), ("intake_date", DESCENDING)])
    await db.meal_plans.create_index([("user_id", ASCENDING), ("plan_date", ASCENDING)])
    await db.water_logs.create_index([("user_id", ASCENDING), ("intake_date", ASCENDING)], unique=True)
    await db.activity_logs.create_index([("user_id", ASCENDING), ("activity_date", DESCENDING)])
    await db.weight_logs.create_index([("user_id", ASCENDING), ("recorded_date", ASCENDING)])
    await db.grocery_items.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
    await db.notifications.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
    await db.user_settings.create_index([("user_id", ASCENDING)], unique=True)
