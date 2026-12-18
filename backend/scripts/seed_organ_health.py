import asyncio
from app.database.indexes import ensure_indexes
from app.database.mongodb import close_db, connect_db, get_database

ORGAN_HEALTH_RECORDS = [
    {
        "organ_name": "Heart & Cardiovascular System",
        "description": "Supports healthy blood pressure, lipid balance, and arterial circulation through soluble fiber, omega-3 fatty acids, potassium, and low sodium intake.",
        "key_nutrients": ["Soluble Fiber", "Omega-3 Fats", "Potassium", "Magnesium"],
        "recommended_foods": ["Oats", "Walnuts", "Flaxseeds", "Spinach", "Salmon (Baked)", "Broccoli"],
        "foods_to_limit": ["Deep-fried snacks", "High-sodium pickles & packaged foods", "Trans fats"],
    },
    {
        "organ_name": "Kidneys & Renal Health",
        "description": "Helps maintain fluid and electrolyte balance. Individuals with chronic kidney disease (CKD) require personalized sodium, potassium, and protein guidance from a nephrologist.",
        "key_nutrients": ["Controlled Sodium", "Balanced Hydration", "Antioxidants"],
        "recommended_foods": ["Apple", "Bell Pepper", "Bottle Gourd (Lauki)", "Cauliflower / Cabbage"],
        "foods_to_limit": ["Excessive salt", "Processed meats", "Sugary colas (Consult doctor for potassium limits)"],
    },
    {
        "organ_name": "Liver & Detoxification",
        "description": "Supports metabolic health and prevents fat accumulation through whole grains, cruciferous vegetables, antioxidants, and avoiding refined sugars.",
        "key_nutrients": ["Dietary Fiber", "Vitamin E", "Polyphenols", "Choline"],
        "recommended_foods": ["Broccoli", "Spinach", "Oats", "Walnuts", "Tofu (Firm)", "Papaya"],
        "foods_to_limit": ["Added fructose/sugary beverages", "Refined flour sweets", "Alcohol"],
    },
    {
        "organ_name": "Pancreas & Blood Sugar Regulation",
        "description": "Promotes steady post-meal insulin response using low-glycemic complex carbohydrates, plant proteins, and high-fiber vegetables.",
        "key_nutrients": ["Slow-Digesting Carbs", "Soluble Fiber", "Plant Protein", "Chromium"],
        "recommended_foods": ["Moong Dal (Split Green Gram)", "Chickpeas (Kabuli Chana)", "Oats", "Guava", "Okra (Bhindi)"],
        "foods_to_limit": ["Refined sugar", "White bread & pastries", "Sweetened fruit juices"],
    },
    {
        "organ_name": "Gut & Digestive System",
        "description": "Nourishes beneficial gut microbiome and eases digestion with prebiotic fibers, fermented foods, and gentle cooked meals.",
        "key_nutrients": ["Prebiotic Fiber", "Probiotics", "Hydration"],
        "recommended_foods": ["Greek Yogurt (Plain)", "Papaya", "Bottle Gourd (Lauki)", "Moong Dal (Split Green Gram)", "Oats"],
        "foods_to_limit": ["Very spicy fried foods", "Excessive caffeine on empty stomach", "Ultra-processed snacks"],
    },
    {
        "organ_name": "Brain & Nervous System",
        "description": "Supports cognitive clarity, memory, and nerve health via omega-3 fats, B-vitamins, folate, and berry antioxidants.",
        "key_nutrients": ["Omega-3 Fatty Acids", "Folate", "Vitamin B12", "Anthocyanins"],
        "recommended_foods": ["Walnuts", "Blueberries", "Chia Seeds", "Spinach", "Boiled Egg", "Salmon (Baked)"],
        "foods_to_limit": ["Refined trans fats", "Excessive added sugars"],
    },
    {
        "organ_name": "Bones & Joints",
        "description": "Strengthens bone mineral density and joint resilience with bioavailable calcium, vitamin D, magnesium, and anti-inflammatory foods.",
        "key_nutrients": ["Calcium", "Vitamin D", "Protein", "Magnesium"],
        "recommended_foods": ["Ragi (Finger Millet)", "Almonds", "Greek Yogurt (Plain)", "Tofu (Firm)", "Broccoli"],
        "foods_to_limit": ["Excessive sodium", "Phosphoric acid sodas"],
    },
    {
        "organ_name": "Thyroid & Metabolic Health",
        "description": "Provides selenium, zinc, iron, and clean protein to support healthy thyroid hormone metabolism.",
        "key_nutrients": ["Selenium", "Iron", "Zinc", "Clean Protein"],
        "recommended_foods": ["Boiled Egg", "Chickpeas (Kabuli Chana)", "Flaxseeds", "Spinach", "Quinoa"],
        "foods_to_limit": ["Raw crucifers in extreme excess", "Ultra-processed soy isolates near thyroid medication timing"],
    },
]


async def seed():
    """Insert organ health guides into MongoDB."""
    await connect_db()
    try:
        db = get_database()
        await ensure_indexes(db)
        for item in ORGAN_HEALTH_RECORDS:
            await db.organ_health.update_one(
                {"organ_name": item["organ_name"]},
                {"$set": item},
                upsert=True,
            )
        total = await db.organ_health.count_documents({})
        print(f"Seeded {len(ORGAN_HEALTH_RECORDS)} organ health guides. Total in DB: {total}")
    finally:
        await close_db()


if __name__ == "__main__":
    asyncio.run(seed())
