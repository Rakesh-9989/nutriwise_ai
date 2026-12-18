import asyncio
from datetime import datetime, timezone
from io import BytesIO
from bson import ObjectId
import httpx
from PIL import Image, ImageDraw

from app.main import app
from app.core import dependencies as deps
from app.core.security import hash_password
from app.api.v1.endpoints import admin as admin_ep
from app.api.v1.endpoints import auth as auth_ep
from app.api.v1.endpoints import chat as chat_ep
from app.api.v1.endpoints import content as content_ep
from app.api.v1.endpoints import diet_plans as diet_ep
from app.api.v1.endpoints import prescriptions as rx_ep
from app.api.v1.endpoints import profiles as profile_ep
from app.tests.test_auth_and_dashboards import _FakeUsersCollection


class _FakeInsertResult:
    def __init__(self, inserted_id):
        self.inserted_id = inserted_id


class _FakeDeleteResult:
    def __init__(self, deleted_count):
        self.deleted_count = deleted_count


class _FakeUpdateResult:
    def __init__(self, matched_count):
        self.matched_count = matched_count


class _FakeCursor:
    def __init__(self, items):
        self._items = list(items)

    def sort(self, field, direction):
        reverse = direction < 0
        self._items.sort(
            key=lambda x: x.get(field) or datetime.min.replace(tzinfo=timezone.utc),
            reverse=reverse,
        )
        return self

    def limit(self, count):
        self._items = self._items[:count]
        return self

    async def to_list(self, length=100):
        return [dict(x) for x in self._items[:length]]


class _FakeGenericCollection:
    def __init__(self, items=None):
        self._items = list(items or [])

    def find(self, query=None, projection=None):
        query = query or {}
        matched = []
        for doc in self._items:
            ok = all(doc.get(k) == v for k, v in query.items())
            if ok:
                matched.append(doc)
        return _FakeCursor(matched)

    async def find_one(self, query):
        for doc in self._items:
            if all(doc.get(k) == v for k, v in query.items()):
                return dict(doc)
        return None

    async def insert_one(self, doc):
        stored = dict(doc)
        oid = stored.get("_id") or ObjectId()
        stored["_id"] = oid
        self._items.append(stored)
        return _FakeInsertResult(oid)

    async def update_one(self, query, update, upsert=False):
        for doc in self._items:
            if all(doc.get(k) == v for k, v in query.items()):
                doc.update(update.get("$set", {}))
                return _FakeUpdateResult(1)
        if upsert:
            new_doc = dict(query)
            new_doc.update(update.get("$setOnInsert", {}))
            new_doc.update(update.get("$set", {}))
            new_doc["_id"] = new_doc.get("_id") or ObjectId()
            self._items.append(new_doc)
            return _FakeUpdateResult(1)
        return _FakeUpdateResult(0)

    async def delete_one(self, query):
        for i, doc in enumerate(self._items):
            if all(doc.get(k) == v for k, v in query.items()):
                self._items.pop(i)
                return _FakeDeleteResult(1)
        return _FakeDeleteResult(0)

    async def delete_many(self, query):
        before = len(self._items)
        self._items = [
            doc for doc in self._items if not all(doc.get(k) == v for k, v in query.items())
        ]
        return _FakeDeleteResult(before - len(self._items))


class _FakeFullDB:
    def __init__(self, users=None, foods=None):
        self.users = _FakeUsersCollection(users)
        self.health_profiles = _FakeGenericCollection()
        self.prescriptions = _FakeGenericCollection()
        self.prescription_errors = _FakeGenericCollection()
        self.diet_plans = _FakeGenericCollection()
        self.chat_messages = _FakeGenericCollection()
        self.foods = _FakeGenericCollection(foods or [])
        self.site_content = _FakeGenericCollection()


def _patch_all_dbs(monkeypatch, db):
    for mod in (auth_ep, profile_ep, rx_ep, diet_ep, chat_ep, admin_ep, content_ep, deps):
        monkeypatch.setattr(mod, "get_database", lambda: db)


def _make_sample_png() -> bytes:
    img = Image.new("RGB", (600, 200), color="white")
    draw = ImageDraw.Draw(img)
    draw.text((20, 30), "Diagnosis: Type 2 Diabetes", fill="black")
    draw.text((20, 70), "Tab Metformin 500mg OD after food", fill="black")
    draw.text((20, 110), "Advise: Low sugar diabetic diet", fill="black")
    buf = BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_health_prescription_diet_and_pdf_flow(monkeypatch, tmp_path):
    now = datetime.now(timezone.utc)
    fake_db = _FakeFullDB(
        foods=[
            {
                "_id": ObjectId(),
                "food_name": "Oats",
                "food_category": "Grains",
                "allergens": [],
                "is_active": True,
            },
            {
                "_id": ObjectId(),
                "food_name": "Peanut Butter",
                "food_category": "Nuts",
                "allergens": ["peanuts"],
                "is_active": True,
            },
        ]
    )
    _patch_all_dbs(monkeypatch, fake_db)
    monkeypatch.setattr(rx_ep, "UPLOAD_ROOT", tmp_path)

    async def run():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            # Register with age & gender
            reg = await client.post(
                "/api/v1/auth/register",
                json={
                    "full_name": "Asha Nair",
                    "email": "asha@example.com",
                    "mobile_number": "9876543210",
                    "age": 34,
                    "gender": "female",
                    "password": "Password@123",
                    "confirm_password": "Password@123",
                },
            )
            assert reg.status_code == 201

            login = await client.post(
                "/api/v1/auth/login",
                json={"identifier": "asha@example.com", "password": "Password@123", "login_type": "user"},
            )
            assert login.status_code == 200
            headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

            # Save health profile
            hp = await client.put(
                "/api/v1/profiles/me",
                headers=headers,
                json={
                    "age": 34,
                    "gender": "female",
                    "health_conditions": ["Type 2 Diabetes"],
                    "allergies": ["peanuts"],
                    "avoided_foods": ["eggplant"],
                    "dietary_preference": "Vegetarian",
                    "health_concerns": "Post-meal glucose spikes",
                    "other_notes": "Daily walk",
                },
            )
            assert hp.status_code == 200
            assert hp.json()["profile"]["dietary_preference"] == "Vegetarian"

            # Upload prescription image (PNG)
            png_bytes = _make_sample_png()
            up = await client.post(
                "/api/v1/prescriptions/upload",
                headers=headers,
                files={"file": ("rx.png", png_bytes, "image/png")},
            )
            assert up.status_code == 201
            rx_id = up.json()["prescription"]["id"]
            assert up.json()["prescription"]["confirmed"] is False

            # Generating plan using unconfirmed prescription is rejected
            unconfirmed_attempt = await client.post(
                "/api/v1/diet-plans/generate",
                headers=headers,
                json={"duration_days": 14, "prescription_id": rx_id},
            )
            assert unconfirmed_attempt.status_code == 400

            # Confirm & correct prescription
            conf = await client.put(
                f"/api/v1/prescriptions/{rx_id}/confirm",
                headers=headers,
                json={
                    "diagnosis": "Type 2 Diabetes",
                    "medications": ["Metformin 500mg", "Warfarin"],
                    "medical_instructions": "Take after breakfast",
                    "dietary_restrictions": ["Low sugar"],
                },
            )
            assert conf.status_code == 200
            assert conf.json()["prescription"]["confirmed"] is True

            # Generate 14-day diet plan (starts with Day 1, subsequent days generate from check-ins)
            gen = await client.post(
                "/api/v1/diet-plans/generate",
                headers=headers,
                json={"duration_days": 14, "prescription_id": rx_id},
            )
            assert gen.status_code == 201
            plan = gen.json()["plan"]
            assert plan["duration_days"] == 14
            assert len(plan["schedule"]) == 1
            assert plan["requires_professional_review"] is True
            assert any("Warfarin" in f for f in plan["medical_risk_flags"])
            assert not any("Peanut" in r for r in plan["recommended_foods"])

            # Download PDF
            pdf_res = await client.get(f"/api/v1/diet-plans/{plan['id']}/pdf", headers=headers)
            assert pdf_res.status_code == 200
            assert pdf_res.headers["content-type"] == "application/pdf"
            assert pdf_res.content[:4] == b"%PDF"

            # List diet plan history
            hist = await client.get("/api/v1/diet-plans/", headers=headers)
            assert hist.status_code == 200
            assert len(hist.json()["plans"]) == 1

            # AI Agent Auto duration from explicit requirement ("10 days")
            auto_10 = await client.post(
                "/api/v1/diet-plans/generate",
                headers=headers,
                json={
                    "duration_mode": "auto",
                    "user_requirement": "Gentle 10 days digestive reset",
                },
            )
            assert auto_10.status_code == 201
            assert auto_10.json()["plan"]["duration_days"] == 10
            assert "10 day" in auto_10.json()["plan"]["duration_reason"].lower()

            # AI Agent Auto duration from chronic health profile (Diabetes + Metformin -> 30 days)
            auto_chronic = await client.post(
                "/api/v1/diet-plans/generate",
                headers=headers,
                json={
                    "duration_mode": "auto",
                    "user_requirement": "Manage blood sugar steadily",
                    "prescription_id": rx_id,
                },
            )
            assert auto_chronic.status_code == 201
            assert auto_chronic.json()["plan"]["duration_days"] == 30

            # Custom 5-day duration starts with Day 1; check-ins generate Day 2 and Day 3
            custom_5 = await client.post(
                "/api/v1/diet-plans/generate",
                headers=headers,
                json={"duration_mode": "custom", "duration_days": 5},
            )
            assert custom_5.status_code == 201
            plan5 = custom_5.json()["plan"]
            assert plan5["duration_days"] == 5
            assert len(plan5["schedule"]) == 1
            plan5_id = plan5["id"]

            # Daily check-in: Day 1 followed -> generates Day 2
            c1 = await client.post(
                f"/api/v1/diet-plans/{plan5_id}/daily-checkin",
                headers=headers,
                json={"day": 1, "followed": True},
            )
            assert c1.status_code == 200
            p_after_1 = c1.json()["plan"]
            assert p_after_1["adherence_summary"]["followed_days"] == 1
            assert len(p_after_1["schedule"]) == 2
            assert p_after_1["schedule"][0]["checkin_status"] == "followed"
            assert p_after_1["schedule"][1]["day"] == 2
            assert p_after_1["schedule"][1]["breakfast"]["food_name"] != p_after_1["schedule"][0]["breakfast"]["food_name"]

            # Daily check-in: Day 2 not followed -> generates adapted Day 3
            c2 = await client.post(
                f"/api/v1/diet-plans/{plan5_id}/daily-checkin",
                headers=headers,
                json={"day": 2, "followed": False, "reason": "Ate outside / heavy"},
            )
            assert c2.status_code == 200
            adapted_plan = c2.json()["plan"]
            assert adapted_plan["adherence_summary"]["missed_days"] == 1
            assert len(adapted_plan["schedule"]) == 3
            assert adapted_plan["schedule"][1]["checkin_status"] == "not_followed"
            assert adapted_plan["schedule"][2]["day"] == 3
            assert adapted_plan["schedule"][2]["adapted"] is True

            # AI Doubt Chat: allergy conflict + medication guardrail + history/clear
            chat_allergy = await client.post(
                "/api/v1/chat/ask",
                headers=headers,
                json={"message": "Can I eat Peanut Butter or stop Metformin?"},
            )
            assert chat_allergy.status_code == 201
            reply_data = chat_allergy.json()["assistant_message"]
            assert any("peanut" in f.lower() for f in reply_data["safety_flags"])
            assert "never stop" in reply_data["message"].lower()

            chat_alcohol = await client.post(
                "/api/v1/chat/ask",
                headers=headers,
                json={"message": "can i drink alcohol"},
            )
            assert chat_alcohol.status_code == 201
            alcohol_reply = chat_alcohol.json()["assistant_message"]
            assert "avoid alcohol" in alcohol_reply["message"].lower()
            assert len(alcohol_reply["safety_flags"]) >= 1

            chat_hist = await client.get("/api/v1/chat/history", headers=headers)
            assert chat_hist.status_code == 200
            assert len(chat_hist.json()["messages"]) == 4

            chat_clear = await client.delete("/api/v1/chat/history", headers=headers)
            assert chat_clear.status_code == 200
            chat_hist_after = await client.get("/api/v1/chat/history", headers=headers)
            assert len(chat_hist_after.json()["messages"]) == 0

    asyncio.run(run())


def test_admin_oversight_foods_and_content(monkeypatch):
    now = datetime.now(timezone.utc)
    admin_id = ObjectId()
    fake_db = _FakeFullDB(
        users=[
            {
                "_id": admin_id,
                "full_name": "Admin User",
                "email": "admin@nutriwise.com",
                "mobile_number": "9999999999",
                "username": "admin",
                "username_lower": "admin",
                "password_hash": hash_password("Admin@12345"),
                "role": "admin",
                "created_at": now,
                "updated_at": now,
            }
        ]
    )
    _patch_all_dbs(monkeypatch, fake_db)

    async def run():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            login = await client.post(
                "/api/v1/auth/login",
                json={"identifier": "admin", "password": "Admin@12345", "login_type": "admin"},
            )
            headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

            # Admin food CRUD
            add_food = await client.post(
                "/api/v1/admin/foods",
                headers=headers,
                json={
                    "food_name": "Quinoa",
                    "food_category": "Grains",
                    "nutrition_per_100g": {"calories": 368, "protein": 14.1, "fiber": 7.0},
                    "allergens": [],
                },
            )
            assert add_food.status_code == 201
            food_id = add_food.json()["food"]["_id"]

            del_food = await client.delete(f"/api/v1/admin/foods/{food_id}", headers=headers)
            assert del_food.status_code == 200

            # Admin update website content & verify public fetch
            upd_content = await client.put(
                "/api/v1/admin/content",
                headers=headers,
                json={
                    "hero_badge": "NutriWise Health",
                    "hero_title": "Smart Diet Planning",
                    "hero_subtitle": "Safe meal plans based on your health and prescription.",
                    "about_summary": "Clinical-safety-first nutrition support.",
                    "health_tip": "Stay hydrated and review plans with your doctor.",
                },
            )
            assert upd_content.status_code == 200

            pub_content = await client.get("/api/v1/content/")
            assert pub_content.status_code == 200
            assert pub_content.json()["content"]["hero_title"] == "Smart Diet Planning"

            # Admin diet plans & prescription error logs
            plans = await client.get("/api/v1/admin/diet-plans", headers=headers)
            assert plans.status_code == 200
            errs = await client.get("/api/v1/admin/prescription-errors", headers=headers)
            assert errs.status_code == 200

    asyncio.run(run())


def test_personalized_meals_differ_across_users():
    from app.services.diet_planner import generate_diet_plan_data

    veg_diabetes = generate_diet_plan_data(
        profile={
            "user_id": "user_veg_1",
            "dietary_preference": "Vegetarian",
            "health_conditions": ["Type 2 Diabetes"],
            "allergies": [],
            "avoided_foods": [],
        },
        prescription=None,
        duration_days=7,
        db_foods=[],
        user_requirement="Manage blood sugar",
    )
    nonveg_hair = generate_diet_plan_data(
        profile={
            "user_id": "user_nonveg_2",
            "dietary_preference": "Non-Vegetarian",
            "health_conditions": ["Hair Fall"],
            "allergies": [],
            "avoided_foods": [],
        },
        prescription=None,
        duration_days=14,
        db_foods=[],
        user_requirement="Improve hair growth and protein",
    )
    veg_other = generate_diet_plan_data(
        profile={
            "user_id": "user_veg_3",
            "dietary_preference": "Vegetarian",
            "health_conditions": [],
            "allergies": [],
            "avoided_foods": [],
        },
        prescription=None,
        duration_days=7,
        db_foods=[],
    )
    veg_fourth = generate_diet_plan_data(
        profile={
            "user_id": "user_veg_4",
            "dietary_preference": "Vegetarian",
            "health_conditions": [],
            "allergies": [],
            "avoided_foods": [],
        },
        prescription=None,
        duration_days=7,
        db_foods=[],
    )

    d1_veg = veg_diabetes["schedule"][0]
    d1_nonveg = nonveg_hair["schedule"][0]
    nonveg_names = " ".join(
        d1_nonveg[s]["food_name"].lower() for s in ("breakfast", "lunch", "dinner", "snack")
    )
    assert any(w in nonveg_names for w in ("chicken", "fish", "egg"))
    assert d1_veg["lunch"]["food_name"] != d1_nonveg["lunch"]["food_name"]
    assert d1_veg["dinner"]["food_name"] != d1_nonveg["dinner"]["food_name"]

    # Two distinct users even without conditions should not get identical full Day 1 menus
    meals_3 = [veg_other["schedule"][0][s]["food_name"] for s in ("breakfast", "lunch", "dinner", "snack")]
    meals_4 = [veg_fourth["schedule"][0][s]["food_name"] for s in ("breakfast", "lunch", "dinner", "snack")]
    assert meals_3 != meals_4

    # Same dietary preference with DIFFERENT symptoms must also vary across slots
    nonveg_hiv = generate_diet_plan_data(
        profile={
            "user_id": "user_nonveg_hiv",
            "dietary_preference": "Non-Vegetarian",
            "health_conditions": ["aids or hiv"],
            "allergies": [],
            "avoided_foods": [],
        },
        prescription=None,
        duration_days=14,
        db_foods=[],
    )
    nonveg_diabetes = generate_diet_plan_data(
        profile={
            "user_id": "user_nonveg_diab",
            "dietary_preference": "Non-Vegetarian",
            "health_conditions": ["diabetes"],
            "allergies": [],
            "avoided_foods": [],
        },
        prescription=None,
        duration_days=14,
        db_foods=[],
    )
    hiv_meals = [nonveg_hiv["schedule"][0][s]["food_name"] for s in ("breakfast", "lunch", "dinner", "snack")]
    hair_meals = [nonveg_hair["schedule"][0][s]["food_name"] for s in ("breakfast", "lunch", "dinner", "snack")]
    diab_nv_meals = [nonveg_diabetes["schedule"][0][s]["food_name"] for s in ("breakfast", "lunch", "dinner", "snack")]
    assert hiv_meals != hair_meals
    assert hiv_meals != diab_nv_meals
    assert hair_meals != diab_nv_meals


def test_llm_structured_food_generation_with_safety_filter(monkeypatch):
    import langchain_openai
    from app.core.config import settings
    from app.agents.diet_agent import adapt_plan_on_checkin_async, diet_agent_graph
    from app.agents import graph as rec_graph_mod
    from app.agents import nodes as rec_nodes_mod

    monkeypatch.setattr(settings, "OPENAI_API_KEY", "sk-test-openai-key")
    monkeypatch.setattr(settings, "OPENAI_MODEL", "gpt-4o-mini")

    class _FakeStructuredRunner:
        def __init__(self, schema):
            self.schema = schema

        async def ainvoke(self, prompt: str):
            name = self.schema.__name__
            if name == "DurationDecision":
                return self.schema(days=10, reason="AI picked 10 days for gentle adaptation.")
            if name == "AiDailyDietFoods":
                slot_cls = self.schema.model_fields["breakfast"].annotation
                return self.schema(
                    breakfast=slot_cls(
                        food_name="AI Amaranth Porridge with Blueberries",
                        quantity="1 bowl (200g)",
                        nutrition="310 kcal | 11g protein | 46g carbs | 7g fats | 8g fiber",
                    ),
                    # Deliberate safety violations: meat for Vegetarian & allergen peanut
                    lunch=slot_cls(
                        food_name="Grilled Chicken Breast Bowl",
                        quantity="150g",
                        nutrition="420 kcal | 35g protein | 30g carbs | 10g fats | 4g fiber",
                    ),
                    dinner=slot_cls(
                        food_name="AI Roasted Foxtail Millet Khichdi",
                        quantity="1.5 bowls (240g)",
                        nutrition="340 kcal | 12g protein | 52g carbs | 6g fats | 8g fiber",
                    ),
                    snack=slot_cls(
                        food_name="Crunchy Peanut Butter Apple Slices",
                        quantity="1 apple + 1 tbsp",
                        nutrition="210 kcal | 5g protein | 22g carbs | 10g fats | 4g fiber",
                    ),
                    recommended_foods=[
                        "AI Amaranth Porridge with Blueberries",
                        "Roasted Peanut Mix",
                        "Steamed Spinach Bowl",
                        "Chia Seed Yogurt",
                    ],
                    foods_to_limit=["Refined white sugar", "Deep-fried snacks"],
                    water_intake_guidance="Drink 2.2 liters of water steadily through the day.",
                    agent_summary="AI-personalized Vegetarian plan tailored for blood sugar stability.",
                )
            if name == "AiNextDayMeals":
                slot_cls = self.schema.model_fields["breakfast"].annotation
                return self.schema(
                    breakfast=slot_cls(
                        food_name="AI Sprouted Moong Methi Chilla",
                        quantity="2 chillas (130g)",
                        nutrition="280 kcal | 14g protein | 36g carbs | 6g fats | 7g fiber",
                    ),
                    lunch=slot_cls(
                        food_name="AI Barley & Lentil Vegetable Bowl",
                        quantity="1 bowl (250g)",
                        nutrition="430 kcal | 16g protein | 64g carbs | 8g fats | 11g fiber",
                    ),
                    dinner=slot_cls(
                        food_name="AI Bottle Gourd Masoor Soup with Bajra Roti",
                        quantity="1 bowl + 1 roti",
                        nutrition="320 kcal | 13g protein | 48g carbs | 6g fats | 8g fiber",
                    ),
                    snack=slot_cls(
                        food_name="AI Mint Roasted Chickpeas",
                        quantity="1 cup (35g)",
                        nutrition="130 kcal | 7g protein | 20g carbs | 2g fats | 5g fiber",
                    ),
                )
            if name == "AiReasonBatch":
                item_cls = self.schema.model_fields["items"].annotation.__args__[0]
                return self.schema(
                    items=[
                        item_cls(
                            food_name="Oats",
                            reason="AI note: Oats provide 10.6g fiber per 100g to help steady blood sugar.",
                        )
                    ]
                )
            raise AssertionError(f"Unexpected schema {name}")

    class _FakeChatOpenAI:
        def __init__(self, **kwargs):
            self.kwargs = kwargs

        def with_structured_output(self, schema):
            return _FakeStructuredRunner(schema)

    monkeypatch.setattr(langchain_openai, "ChatOpenAI", _FakeChatOpenAI)

    async def run():
        # 1. Diet Agent generates AI meals and blocks unsafe meat/peanut outputs
        res = await diet_agent_graph.ainvoke(
            {
                "profile": {
                    "user_id": "ai_user_1",
                    "age": 31,
                    "gender": "female",
                    "dietary_preference": "Vegetarian",
                    "health_conditions": ["Diabetes"],
                    "allergies": ["peanuts"],
                    "avoided_foods": [],
                },
                "prescription": None,
                "db_foods": [],
                "duration_mode": "auto",
                "requested_days": None,
                "user_requirement": "Control fasting sugar",
                "plan_variant": 0,
                "selected_days": 14,
                "duration_reason": "",
                "agent_summary": "",
                "risk_flags": [],
                "plan_data": {},
            }
        )
        plan = res["plan_data"]
        assert plan["ai_generated"] is True
        assert plan["generation_source"] == "openai_llm"
        day1 = plan["schedule"][0]
        assert day1["breakfast"]["food_name"] == "AI Amaranth Porridge with Blueberries"
        assert day1["dinner"]["food_name"] == "AI Roasted Foxtail Millet Khichdi"
        # Unsafe AI items ("Chicken" for Vegetarian and "Peanut" allergy) must be filtered out
        assert "chicken" not in day1["lunch"]["food_name"].lower()
        assert "peanut" not in day1["snack"]["food_name"].lower()
        assert all("peanut" not in item.lower() for item in plan["recommended_foods"])

        # 2. Check-in triggers AI next-day adaptation
        plan_doc = {"user_id": "ai_user_1", **plan}
        checkin = await adapt_plan_on_checkin_async(
            plan_doc=plan_doc,
            day_number=1,
            followed=False,
            reason="Too busy at work",
        )
        assert len(checkin["schedule"]) == 2
        assert checkin["schedule"][1]["breakfast"]["food_name"] == "AI Sprouted Moong Methi Chilla"

        # 3. Recommendation graph enriches eligible DB foods with AI explanations
        class _RecFakeDB:
            def __init__(self):
                self.health_profiles = _FakeGenericCollection(
                    [{"user_id": "ai_user_1", "dietary_preference": "Vegetarian", "health_conditions": ["Diabetes"], "allergies": ["peanuts"]}]
                )
                self.foods = _FakeGenericCollection(
                    [
                        {
                            "_id": ObjectId(),
                            "food_name": "Oats",
                            "food_category": "Grains",
                            "nutrition_per_100g": {"calories": 389, "protein": 16.9, "carbohydrates": 66.3, "fats": 6.9, "fiber": 10.6},
                            "allergens": [],
                            "is_active": True,
                        },
                        {
                            "_id": ObjectId(),
                            "food_name": "Peanut Butter",
                            "food_category": "Nuts",
                            "nutrition_per_100g": {"calories": 588, "protein": 25.0, "carbohydrates": 20.0, "fats": 50.0, "fiber": 6.0},
                            "allergens": ["peanuts"],
                            "is_active": True,
                        },
                    ]
                )

        monkeypatch.setattr(rec_nodes_mod, "get_database", lambda: _RecFakeDB())
        rec_res = await rec_graph_mod.nutrition_graph.ainvoke(
            {
                "user_id": "ai_user_1",
                "profile": {},
                "foods": [],
                "analysis": [],
                "eligible_foods": [],
                "recommendations": [],
                "messages": [],
            }
        )
        recs = rec_res["recommendations"]
        assert len(recs) == 1
        assert recs[0]["food_name"] == "Oats"
        assert recs[0]["reason"].startswith("AI note:")

    asyncio.run(run())


def test_same_user_different_diseases_receive_different_foods():
    from app.agents.graph import _evaluate_food_suitability
    from app.services.diet_planner import generate_diet_plan_data

    diseases = [
        ["Type 2 Diabetes"],
        ["Kidney Disease"],
        ["Asthma"],
        ["Uric Acid / Gout"],
        ["Hypothyroid"],
    ]
    meal_signatures = []
    prior_names = []
    for idx, cond in enumerate(diseases):
        plan = generate_diet_plan_data(
            profile={
                "user_id": "same_user_abhi",
                "dietary_preference": "Non-Vegetarian",
                "health_conditions": cond,
                "allergies": [],
                "avoided_foods": [],
            },
            prescription=None,
            duration_days=7,
            db_foods=[],
            user_requirement="",
            plan_variant=idx,
            avoid_repeat_names=prior_names,
        )
        day1 = plan["schedule"][0]
        names = [
            day1["breakfast"]["food_name"],
            day1["lunch"]["food_name"],
            day1["dinner"]["food_name"],
            day1["snack"]["food_name"],
        ]
        # Every disease must produce a distinct meal combination from the previous run
        if prior_names:
            assert set(names) != set(prior_names[-4:])
        prior_names.extend(names)
        meal_signatures.append(tuple(names))

    assert len(set(meal_signatures)) == len(diseases)

    # Also verify graph recommendation suitability differentiates Kidney vs Uric Acid vs Diabetes
    salmon = {
        "food_name": "Salmon",
        "food_category": "Proteins",
        "nutrition_per_100g": {"calories": 208, "protein": 20.0, "carbohydrates": 0.0, "fats": 13.0, "fiber": 0.0},
    }
    apple = {
        "food_name": "Apple",
        "food_category": "Fruits",
        "nutrition_per_100g": {"calories": 52, "protein": 0.3, "carbohydrates": 13.8, "fats": 0.2, "fiber": 2.4},
    }
    kidney_apple = _evaluate_food_suitability(apple, {"dietary_preference": "Non-Vegetarian", "health_conditions": ["kidney"]})
    gout_salmon = _evaluate_food_suitability(salmon, {"dietary_preference": "Non-Vegetarian", "health_conditions": ["uric acid"]})
    thyroid_salmon = _evaluate_food_suitability(salmon, {"dietary_preference": "Non-Vegetarian", "health_conditions": ["thyroid"]})

    assert kidney_apple[0] == "include" and kidney_apple[1] > 0.80
    assert gout_salmon[0] == "limit"
    assert thyroid_salmon[0] == "include" and thyroid_salmon[1] > 0.85
