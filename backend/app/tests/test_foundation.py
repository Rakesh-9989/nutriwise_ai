import asyncio
import httpx

from app.main import app
from app.agents import nodes as agent_nodes
from app.agents.graph import nutrition_graph, rank_recommendations
from app.agents.nodes import analyze_nutrition, safety_check
from app.api.v1.endpoints import foods as foods_endpoint


class _FakeCursor:
    def __init__(self, items):
        self._items = items

    def limit(self, count):
        return _FakeCursor(self._items[:count])

    async def to_list(self, length=20):
        return [dict(item) for item in self._items[:length]]


class _FakeInsertResult:
    def __init__(self, inserted_id):
        self.inserted_id = inserted_id


class _FakeFoodsCollection:
    def __init__(self, items):
        self._items = items

    def find(self, query, projection=None):
        regex = query.get("food_name", {}).get("$regex", "").lower()
        if regex:
            filtered = [f for f in self._items if regex in f["food_name"].lower()]
        elif query.get("is_active") is True:
            filtered = [f for f in self._items if f.get("is_active", True)]
        else:
            filtered = self._items
        return _FakeCursor(filtered)

    async def insert_one(self, document):
        new_id = str(len(self._items) + 1)
        stored = dict(document)
        stored["_id"] = new_id
        self._items.append(stored)
        return _FakeInsertResult(new_id)

    async def count_documents(self, query):
        return len(self._items)


class _FakeProfilesCollection:
    def __init__(self, profiles):
        self._profiles = profiles

    async def find_one(self, query):
        return self._profiles.get(query.get("user_id"))


class _FakeDB:
    def __init__(self, items, profiles=None):
        self.foods = _FakeFoodsCollection(items)
        self.health_profiles = _FakeProfilesCollection(profiles or {})


def test_health_and_home():
    async def run():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            res_home = await client.get("/")
            assert res_home.status_code == 200
            assert res_home.json()["status"] == "running"

            res_health = await client.get("/health")
            assert res_health.status_code == 200
            assert res_health.json() == {"status": "healthy"}

    asyncio.run(run())


def test_single_server_spa_serving(monkeypatch, tmp_path):
    from app.core.config import settings

    dist_dir = tmp_path / "dist"
    assets_dir = dist_dir / "assets"
    assets_dir.mkdir(parents=True)
    (dist_dir / "index.html").write_text("<html><body>NutriWise SPA</body></html>", encoding="utf-8")
    (assets_dir / "app.js").write_text("console.log('nutriwise');", encoding="utf-8")

    monkeypatch.setattr(settings, "APP_ENV", "production")
    monkeypatch.setattr(settings, "SERVE_FRONTEND", True)
    monkeypatch.setattr(settings, "FRONTEND_DIST_DIR", str(dist_dir))

    async def run():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            root_res = await client.get("/")
            assert root_res.status_code == 200
            assert "NutriWise SPA" in root_res.text

            route_res = await client.get("/dashboard")
            assert route_res.status_code == 200
            assert "NutriWise SPA" in route_res.text

            asset_res = await client.get("/assets/app.js")
            assert asset_res.status_code == 200
            assert "console.log('nutriwise')" in asset_res.text

            api_miss = await client.get("/api/v1/does-not-exist")
            assert api_miss.status_code == 404

    asyncio.run(run())


def test_search_foods_with_mock_db(monkeypatch):
    sample = [
        {
            "_id": "1",
            "food_name": "Oats",
            "food_category": "Grains",
            "nutrition_per_100g": {"calories": 389, "protein": 16.9, "fiber": 10.6},
        },
        {
            "_id": "2",
            "food_name": "Spinach",
            "food_category": "Vegetables",
            "nutrition_per_100g": {"calories": 23, "protein": 2.9, "fiber": 2.2},
        },
    ]
    monkeypatch.setattr(foods_endpoint, "get_database", lambda: _FakeDB(sample))

    async def run():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            res = await client.get("/api/v1/foods/?search=oats")
            assert res.status_code == 200
            data = res.json()
            assert data["count"] == 1
            assert data["foods"][0]["food_name"] == "Oats"

    asyncio.run(run())


def test_create_food_with_mock_db(monkeypatch):
    sample = []
    monkeypatch.setattr(foods_endpoint, "get_database", lambda: _FakeDB(sample))

    async def run():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            res = await client.post(
                "/api/v1/foods/",
                json={
                    "food_name": "Banana",
                    "food_category": "Fruits",
                    "nutrition_per_100g": {
                        "calories": 89,
                        "protein": 1.1,
                        "carbohydrates": 22.8,
                        "fats": 0.3,
                        "fiber": 2.6,
                    },
                },
            )
            assert res.status_code == 201
            created = res.json()
            assert created["message"] == "Food saved successfully"
            assert created["food_id"] == "1"

            search_res = await client.get("/api/v1/foods/?search=banana")
            assert search_res.status_code == 200
            assert search_res.json()["count"] == 1

    asyncio.run(run())


def test_agent_nodes_and_allergy_safety():
    foods = [
        {
            "_id": "1",
            "food_name": "Oats",
            "nutrition_per_100g": {"calories": 389, "protein": 16.9, "fiber": 10.6},
            "allergens": [],
        },
        {
            "_id": "2",
            "food_name": "Peanut Butter",
            "nutrition_per_100g": {"calories": 588, "protein": 25.0, "fiber": 6.0},
            "allergens": ["Peanuts"],
        },
    ]

    async def run():
        analysis_out = await analyze_nutrition({"foods": foods})
        assert len(analysis_out["analysis"]) == 2

        safety_out = await safety_check(
            {"profile": {"allergies": ["peanuts"]}, "foods": foods}
        )
        assert [f["food_name"] for f in safety_out["eligible_foods"]] == ["Oats"]

        ranked = rank_recommendations(safety_out)
        assert len(ranked["recommendations"]) == 1
        assert ranked["recommendations"][0]["food_name"] == "Oats"

    asyncio.run(run())


def test_recommendations_endpoint_with_mock_db(monkeypatch):
    sample_foods = [
        {
            "_id": "1",
            "food_name": "Oats",
            "nutrition_per_100g": {"calories": 389, "protein": 16.9, "fiber": 10.6},
            "allergens": [],
            "is_active": True,
        },
        {
            "_id": "2",
            "food_name": "Peanut Butter",
            "nutrition_per_100g": {"calories": 588, "protein": 25.0, "fiber": 6.0},
            "allergens": ["peanuts"],
            "is_active": True,
        },
    ]
    sample_profiles = {
        "user-1": {"user_id": "user-1", "allergies": ["peanuts"]},
    }
    monkeypatch.setattr(
        agent_nodes,
        "get_database",
        lambda: _FakeDB(sample_foods, sample_profiles),
    )

    async def run():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            res = await client.post(
                "/api/v1/recommendations/generate",
                json={"user_id": "user-1"},
            )
            assert res.status_code == 200
            payload = res.json()
            assert payload["success"] is True
            assert [r["food_name"] for r in payload["recommendations"]] == ["Oats"]

    asyncio.run(run())
