import asyncio
from bson import ObjectId
import httpx

from app.main import app
from app.core import dependencies as deps
from app.agents import nodes as agent_nodes
from app.api.v1.endpoints import auth as auth_ep
from app.api.v1.endpoints import food_intake as intake_ep
from app.api.v1.endpoints import organ_health as organ_ep
from app.api.v1.endpoints import profiles as profile_ep
from app.api.v1.endpoints import recommendations as rec_ep
from app.tests.test_auth_and_dashboards import _FakeUsersCollection
from app.tests.test_diet_and_prescriptions import _FakeGenericCollection


class _FakeThesisCollection(_FakeGenericCollection):
    def __init__(self, items=None):
        super().__init__(items)

    def find(self, query=None, projection=None):
        query = query or {}
        if "organ_name" in query and isinstance(query["organ_name"], dict):
            regex = query["organ_name"].get("$regex", "").lower()
            matched = [d for d in self._items if regex in d.get("organ_name", "").lower()]
            from app.tests.test_diet_and_prescriptions import _FakeCursor
            return _FakeCursor(matched)
        return super().find(query, projection)

    async def insert_many(self, docs):
        for doc in docs:
            await self.insert_one(doc)


class _FakeThesisDB:
    def __init__(self, foods=None, organs=None):
        self.users = _FakeUsersCollection()
        self.health_profiles = _FakeThesisCollection()
        self.foods = _FakeThesisCollection(foods or [])
        self.organ_health = _FakeThesisCollection(organs or [])
        self.recommendations = _FakeThesisCollection()
        self.food_intake = _FakeThesisCollection()


def test_thesis_modules_bmi_recommendations_organ_and_intake(monkeypatch):
    oats_id = ObjectId()
    chicken_id = ObjectId()
    peanut_id = ObjectId()

    fake_db = _FakeThesisDB(
        foods=[
            {
                "_id": oats_id,
                "food_name": "Oats",
                "food_category": "Grains",
                "nutrition_per_100g": {"calories": 389, "protein": 16.9, "carbohydrates": 66.3, "fats": 6.9, "fiber": 10.6},
                "allergens": [],
                "is_active": True,
            },
            {
                "_id": chicken_id,
                "food_name": "Chicken Breast (Grilled)",
                "food_category": "Proteins",
                "nutrition_per_100g": {"calories": 165, "protein": 31.0, "carbohydrates": 0.0, "fats": 3.6, "fiber": 0.0},
                "allergens": [],
                "is_active": True,
            },
            {
                "_id": peanut_id,
                "food_name": "Peanut Butter",
                "food_category": "Nuts & Seeds",
                "nutrition_per_100g": {"calories": 588, "protein": 25.0, "carbohydrates": 20.0, "fats": 50.0, "fiber": 6.0},
                "allergens": ["peanuts"],
                "is_active": True,
            },
        ],
        organs=[
            {
                "_id": ObjectId(),
                "organ_name": "Heart & Cardiovascular System",
                "description": "Supports cardiovascular circulation.",
                "key_nutrients": ["Soluble Fiber", "Omega-3 Fats"],
                "recommended_foods": ["Oats", "Walnuts"],
                "foods_to_limit": ["Trans fats"],
            },
            {
                "_id": ObjectId(),
                "organ_name": "Kidneys & Renal Health",
                "description": "Maintains fluid and mineral balance.",
                "key_nutrients": ["Controlled Sodium"],
                "recommended_foods": ["Apple"],
                "foods_to_limit": ["Excessive salt"],
            },
        ],
    )
    for mod in (auth_ep, profile_ep, rec_ep, organ_ep, intake_ep, agent_nodes, deps):
        monkeypatch.setattr(mod, "get_database", lambda: fake_db)

    async def run():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            await client.post(
                "/api/v1/auth/register",
                json={
                    "full_name": "Kiran Rao",
                    "email": "kiran@example.com",
                    "mobile_number": "9876543210",
                    "age": 30,
                    "gender": "male",
                    "password": "Password@123",
                    "confirm_password": "Password@123",
                },
            )
            login = await client.post(
                "/api/v1/auth/login",
                json={"identifier": "kiran@example.com", "password": "Password@123", "login_type": "user"},
            )
            headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

            # 1. Health profile auto-computes BMI & calorie_goal
            hp = await client.put(
                "/api/v1/profiles/me",
                headers=headers,
                json={
                    "age": 30,
                    "gender": "male",
                    "height_cm": 175,
                    "weight_kg": 70,
                    "activity_level": "moderate",
                    "health_conditions": ["Cholesterol"],
                    "allergies": ["peanuts"],
                    "avoided_foods": [],
                    "dietary_preference": "Vegetarian",
                },
            )
            assert hp.status_code == 200
            prof = hp.json()["profile"]
            assert prof["bmi"] == 22.9
            assert prof["calorie_goal"] > 1500

            # 2. Personalized Food Recommendation (Include vs Limit + Allergen exclusion)
            rec = await client.post("/api/v1/recommendations/generate-my", headers=headers)
            assert rec.status_code == 200
            rec_data = rec.json()
            assert any(r["food_name"] == "Oats" for r in rec_data["include_foods"])
            assert any(r["food_name"] == "Chicken Breast (Grilled)" for r in rec_data["limit_foods"])
            assert not any(r["food_name"] == "Peanut Butter" for r in rec_data["recommendations"])

            # 3. Organ Health module
            organs = await client.get("/api/v1/organ-health/?search=heart")
            assert organs.status_code == 200
            assert organs.json()["count"] == 1
            assert "Heart" in organs.json()["organs"][0]["organ_name"]

            # 4. Food Intake & Health Tracking module (50g Oats -> 194.5 kcal)
            log_res = await client.post(
                "/api/v1/food-intake/",
                headers=headers,
                json={
                    "food_id": str(oats_id),
                    "quantity_grams": 50,
                    "meal_type": "breakfast",
                    "weight_kg": 69.5,
                },
            )
            assert log_res.status_code == 201
            entry = log_res.json()["entry"]
            assert entry["calories_consumed"] == 194.5
            assert entry["protein_g"] == 8.4 or entry["protein_g"] == 8.5

            summary_res = await client.get("/api/v1/food-intake/", headers=headers)
            assert summary_res.status_code == 200
            assert summary_res.json()["summary"]["total_calories"] == 194.5

            del_res = await client.delete(f"/api/v1/food-intake/{entry['id']}", headers=headers)
            assert del_res.status_code == 200

    asyncio.run(run())
