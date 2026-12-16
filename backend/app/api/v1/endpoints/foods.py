import re
from typing import List
from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, Field
from app.database.mongodb import get_database

router = APIRouter()


class NutritionPer100g(BaseModel):
    """Nutritional values per 100g serving."""

    calories: float = Field(ge=0)
    protein: float = Field(default=0, ge=0)
    carbohydrates: float = Field(default=0, ge=0)
    fats: float = Field(default=0, ge=0)
    fiber: float = Field(default=0, ge=0)


class FoodCreate(BaseModel):
    """Request payload for creating a food record in MongoDB."""

    food_name: str = Field(min_length=1, max_length=120)
    food_category: str = Field(min_length=1, max_length=80)
    nutrition_per_100g: NutritionPer100g
    allergens: List[str] = Field(default_factory=list)
    data_source: str = Field(default="User entry", max_length=120)


@router.get("/")
async def search_foods(search: str = Query(default="", max_length=100)):
    """Search active foods by name (up to 20 records)."""
    db = get_database()
    query = {}
    if search.strip():
        escaped = re.escape(search.strip())
        query = {"food_name": {"$regex": escaped, "$options": "i"}}

    cursor = db.foods.find(
        query,
        {
            "food_name": 1,
            "food_category": 1,
            "nutrition_per_100g": 1,
            "allergens": 1,
        },
    ).limit(20)
    foods = await cursor.to_list(length=20)
    for food in foods:
        food["_id"] = str(food["_id"])

    return {
        "count": len(foods),
        "foods": foods,
    }


@router.post("/", status_code=status.HTTP_201_CREATED)
async def create_food(food: FoodCreate):
    """Insert a new food record into the MongoDB foods collection."""
    db = get_database()
    food_data = food.model_dump()
    food_data["food_name"] = food_data["food_name"].strip()
    food_data["food_category"] = food_data["food_category"].strip()
    food_data["is_active"] = True

    if not food_data["food_name"] or not food_data["food_category"]:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Food name and category cannot be blank.",
        )

    result = await db.foods.insert_one(food_data)
    saved_id = str(result.inserted_id)
    food_data["_id"] = saved_id

    return {
        "message": "Food saved successfully",
        "food_id": saved_id,
        "food": food_data,
    }
