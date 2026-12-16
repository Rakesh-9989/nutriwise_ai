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
                    "password": "Password123",
                    "confirm_password": "Password123",
                },
            )
            assert reg.status_code == 201

            login = await client.post(
                "/api/v1/auth/login",
                json={"identifier": "asha@example.com", "password": "Password123", "login_type": "user"},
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

            # Generate 14-day diet plan
            gen = await client.post(
                "/api/v1/diet-plans/generate",
                headers=headers,
                json={"duration_days": 14, "prescription_id": rx_id},
            )
            assert gen.status_code == 201
            plan = gen.json()["plan"]
            assert plan["duration_days"] == 14
            assert len(plan["schedule"]) == 14
            assert plan["requires_professional_review"] is True
            assert any("Warfarin" in f for f in plan["medical_risk_flags"])
            assert not any("Peanut" in r for r in plan["recommended_foods"])
            # Consecutive days should vary breakfast
            assert plan["schedule"][0]["breakfast"]["food_name"] != plan["schedule"][1]["breakfast"]["food_name"]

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

            # Custom 5-day duration
            custom_5 = await client.post(
                "/api/v1/diet-plans/generate",
                headers=headers,
                json={"duration_mode": "custom", "duration_days": 5},
            )
            assert custom_5.status_code == 201
            assert len(custom_5.json()["plan"]["schedule"]) == 5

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

            chat_hist = await client.get("/api/v1/chat/history", headers=headers)
            assert chat_hist.status_code == 200
            assert len(chat_hist.json()["messages"]) == 2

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
