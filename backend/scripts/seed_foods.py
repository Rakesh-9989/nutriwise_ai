import asyncio
from app.database.mongodb import connect_db, close_db, get_database
from app.database.indexes import ensure_indexes

SAMPLE_FOODS = [
    {
        "food_name": "Oats",
        "food_category": "Grains",
        "nutrition_per_100g": {
            "calories": 389,
            "protein": 16.9,
            "carbohydrates": 66.3,
            "fats": 6.9,
            "fiber": 10.6,
        },
        "allergens": [],
        "is_active": True,
        "data_source": "Starter illustrative seed",
    },
    {
        "food_name": "Spinach",
        "food_category": "Vegetables",
        "nutrition_per_100g": {
            "calories": 23,
            "protein": 2.9,
            "carbohydrates": 3.6,
            "fats": 0.4,
            "fiber": 2.2,
        },
        "allergens": [],
        "is_active": True,
        "data_source": "Starter illustrative seed",
    },
    {
        "food_name": "Peanut Butter",
        "food_category": "Nuts & Seeds",
        "nutrition_per_100g": {
            "calories": 588,
            "protein": 25.0,
            "carbohydrates": 20.0,
            "fats": 50.0,
            "fiber": 6.0,
        },
        "allergens": ["peanuts"],
        "is_active": True,
        "data_source": "Starter illustrative seed",
    },
]


async def seed():
    """Insert starter food records and ensure MongoDB indexes exist."""
    await connect_db()
    try:
        db = get_database()
        await ensure_indexes(db)
        for food in SAMPLE_FOODS:
            await db.foods.update_one(
                {"food_name": food["food_name"]},
                {"$setOnInsert": food},
                upsert=True,
            )
        print(f"Seeded {len(SAMPLE_FOODS)} sample food records.")
    finally:
        await close_db()


if __name__ == "__main__":
    asyncio.run(seed())
