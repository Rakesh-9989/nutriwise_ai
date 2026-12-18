import asyncio
from datetime import datetime, timezone
from bson import ObjectId
import httpx

from app.main import app
from app.core import dependencies as deps
from app.core.security import hash_password
from app.api.v1.endpoints import admin as admin_ep
from app.api.v1.endpoints import auth as auth_ep
from app.api.v1.endpoints import users as users_ep


class _FakeInsertResult:
    def __init__(self, inserted_id):
        self.inserted_id = inserted_id


class _FakeDeleteResult:
    def __init__(self, deleted_count):
        self.deleted_count = deleted_count


class _FakeUserCursor:
    def __init__(self, items):
        self._items = list(items)

    def sort(self, field, direction):
        reverse = direction < 0
        self._items.sort(key=lambda x: x.get(field) or datetime.min.replace(tzinfo=timezone.utc), reverse=reverse)
        return self

    async def to_list(self, length=500):
        return [dict(item) for item in self._items[:length]]


def _matches_condition(doc, cond):
    for key, val in cond.items():
        if key == "$or":
            if not any(_matches_condition(doc, sub) for sub in val):
                return False
        elif isinstance(val, dict) and "$ne" in val:
            if doc.get(key) == val["$ne"]:
                return False
        else:
            if doc.get(key) != val:
                return False
    return True


class _FakeUsersCollection:
    def __init__(self, items=None):
        self._items = list(items or [])

    def find(self, query):
        matched = [doc for doc in self._items if _matches_condition(doc, query)]
        return _FakeUserCursor(matched)

    async def find_one(self, query):
        for doc in self._items:
            if _matches_condition(doc, query):
                return dict(doc)
        return None

    async def insert_one(self, doc):
        stored = dict(doc)
        oid = stored.get("_id") or ObjectId()
        stored["_id"] = oid
        self._items.append(stored)
        return _FakeInsertResult(oid)

    async def update_one(self, query, update):
        for doc in self._items:
            if _matches_condition(doc, query):
                doc.update(update.get("$set", {}))
                return

    async def delete_one(self, query):
        for idx, doc in enumerate(self._items):
            if _matches_condition(doc, query):
                self._items.pop(idx)
                return _FakeDeleteResult(1)
        return _FakeDeleteResult(0)


class _FakeUserDB:
    def __init__(self, users=None):
        self.users = _FakeUsersCollection(users)


def _patch_user_dbs(monkeypatch, fake_db):
    monkeypatch.setattr(auth_ep, "get_database", lambda: fake_db)
    monkeypatch.setattr(users_ep, "get_database", lambda: fake_db)
    monkeypatch.setattr(admin_ep, "get_database", lambda: fake_db)
    monkeypatch.setattr(deps, "get_database", lambda: fake_db)


def test_register_login_forgot_password_and_profile(monkeypatch):
    fake_db = _FakeUserDB()
    _patch_user_dbs(monkeypatch, fake_db)

    async def run():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            # 1. Register user
            reg_res = await client.post(
                "/api/v1/auth/register",
                json={
                    "full_name": "Priya Sharma",
                    "email": "priya@example.com",
                    "mobile_number": "9876543210",
                    "username": "priya_s",
                    "password": "Password@123",
                    "confirm_password": "Password@123",
                },
            )
            assert reg_res.status_code == 201
            assert reg_res.json()["user"]["role"] == "user"

            # 2. Duplicate registration rejected
            dup_res = await client.post(
                "/api/v1/auth/register",
                json={
                    "full_name": "Priya Two",
                    "email": "priya@example.com",
                    "mobile_number": "9876543211",
                    "username": "priya_two",
                    "password": "Password@123",
                    "confirm_password": "Password@123",
                },
            )
            assert dup_res.status_code == 409

            # 3. Standard user cannot log in via admin mode
            admin_attempt = await client.post(
                "/api/v1/auth/login",
                json={
                    "identifier": "priya_s",
                    "password": "Password@123",
                    "login_type": "admin",
                },
            )
            assert admin_attempt.status_code == 403

            # 4. User login succeeds
            login_res = await client.post(
                "/api/v1/auth/login",
                json={
                    "identifier": "priya_s",
                    "password": "Password@123",
                    "login_type": "user",
                },
            )
            assert login_res.status_code == 200
            token = login_res.json()["access_token"]
            headers = {"Authorization": f"Bearer {token}"}

            # 5. Update own profile
            upd_res = await client.put(
                "/api/v1/users/me",
                headers=headers,
                json={
                    "full_name": "Priya K Sharma",
                    "email": "priya@example.com",
                    "mobile_number": "9876543210",
                    "username": "priya_s",
                },
            )
            assert upd_res.status_code == 200
            assert upd_res.json()["user"]["full_name"] == "Priya K Sharma"

            # 6. User blocked from admin dashboard API
            forbidden_admin = await client.get("/api/v1/admin/users", headers=headers)
            assert forbidden_admin.status_code == 403

            # 7. Forgot password flow
            reset_res = await client.post(
                "/api/v1/auth/forgot-password",
                json={
                    "identifier": "priya@example.com",
                    "mobile_number": "9876543210",
                    "new_password": "NewPassword@123",
                    "confirm_password": "NewPassword@123",
                },
            )
            assert reset_res.status_code == 200

            relogin_res = await client.post(
                "/api/v1/auth/login",
                json={
                    "identifier": "priya@example.com",
                    "password": "NewPassword@123",
                    "login_type": "user",
                },
            )
            assert relogin_res.status_code == 200

    asyncio.run(run())


def test_admin_login_and_user_management(monkeypatch):
    now = datetime.now(timezone.utc)
    admin_id = ObjectId()
    user_id = ObjectId()
    fake_db = _FakeUserDB(
        [
            {
                "_id": admin_id,
                "full_name": "Admin One",
                "email": "admin@nutriwise.com",
                "mobile_number": "9999999999",
                "username": "admin",
                "username_lower": "admin",
                "password_hash": hash_password("Admin@12345"),
                "role": "admin",
                "created_at": now,
                "updated_at": now,
            },
            {
                "_id": user_id,
                "full_name": "Normal User",
                "email": "user@example.com",
                "mobile_number": "8888888888",
                "username": "normal_user",
                "username_lower": "normal_user",
                "password_hash": hash_password("User@12345"),
                "role": "user",
                "created_at": now,
                "updated_at": now,
            },
        ]
    )
    _patch_user_dbs(monkeypatch, fake_db)

    async def run():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            login_res = await client.post(
                "/api/v1/auth/login",
                json={
                    "identifier": "admin",
                    "password": "Admin@12345",
                    "login_type": "admin",
                },
            )
            assert login_res.status_code == 200
            headers = {"Authorization": f"Bearer {login_res.json()['access_token']}"}

            list_res = await client.get("/api/v1/admin/users", headers=headers)
            assert list_res.status_code == 200
            assert list_res.json()["total_users"] == 2

            update_res = await client.put(
                f"/api/v1/admin/users/{user_id}",
                headers=headers,
                json={
                    "full_name": "Updated User",
                    "email": "user@example.com",
                    "mobile_number": "8888888888",
                    "username": "normal_user",
                    "role": "user",
                },
            )
            assert update_res.status_code == 200
            assert update_res.json()["user"]["full_name"] == "Updated User"

            del_res = await client.delete(
                f"/api/v1/admin/users/{user_id}", headers=headers
            )
            assert del_res.status_code == 200

            list_after = await client.get("/api/v1/admin/users", headers=headers)
            assert list_after.json()["total_users"] == 1

    asyncio.run(run())


def test_admin_can_view_complete_user_details(monkeypatch):
    from app.tests.test_diet_and_prescriptions import _FakeGenericCollection

    now = datetime.now(timezone.utc)
    admin_id = ObjectId()
    user_id = ObjectId()

    class _FakeRichAdminDB:
        def __init__(self):
            self.users = _FakeUsersCollection(
                [
                    {
                        "_id": admin_id,
                        "full_name": "Admin One",
                        "email": "admin@nutriwise.com",
                        "mobile_number": "9999999999",
                        "username": "admin",
                        "username_lower": "admin",
                        "password_hash": hash_password("Admin@12345"),
                        "role": "admin",
                        "email_verified": True,
                        "created_at": now,
                        "updated_at": now,
                    },
                    {
                        "_id": user_id,
                        "full_name": "Meera Nair",
                        "email": "meera@example.com",
                        "mobile_number": "9123456780",
                        "username": "meera_n",
                        "username_lower": "meera_n",
                        "password_hash": hash_password("User@12345"),
                        "role": "user",
                        "age": 29,
                        "gender": "female",
                        "email_verified": True,
                        "created_at": now,
                        "updated_at": now,
                    },
                ]
            )
            self.health_profiles = _FakeGenericCollection(
                [
                    {
                        "_id": ObjectId(),
                        "user_id": str(user_id),
                        "age": 29,
                        "gender": "female",
                        "height_cm": 162.0,
                        "weight_kg": 60.0,
                        "bmi": 22.9,
                        "activity_level": "moderate",
                        "calorie_goal": 1850,
                        "dietary_preference": "Vegetarian",
                        "health_conditions": ["iron deficiency"],
                        "allergies": ["peanuts"],
                        "avoided_foods": ["white sugar"],
                        "health_concerns": "Low energy in mornings",
                        "updated_at": now,
                    }
                ]
            )
            self.user_settings = _FakeGenericCollection(
                [
                    {
                        "_id": ObjectId(),
                        "user_id": str(user_id),
                        "calorie_goal": 1850,
                        "water_goal_ml": 2500,
                        "steps_goal": 8500,
                        "target_weight_kg": 57.0,
                    }
                ]
            )
            self.diet_plans = _FakeGenericCollection(
                [
                    {
                        "_id": ObjectId(),
                        "user_id": str(user_id),
                        "duration_days": 14,
                        "duration_mode": "auto",
                        "dietary_preference": "Vegetarian",
                        "adherence_summary": {"adherence_percent": 75},
                        "requires_professional_review": True,
                        "medical_risk_flags": ["iron deficiency"],
                        "created_at": now,
                    }
                ]
            )
            self.prescriptions = _FakeGenericCollection(
                [
                    {
                        "_id": ObjectId(),
                        "user_id": str(user_id),
                        "file_name": "meera_rx.pdf",
                        "confirmed": True,
                        "diagnosis": "Mild Anemia",
                        "dietary_restrictions": ["Avoid tea immediately after iron-rich meals"],
                        "created_at": now,
                    }
                ]
            )
            self.food_intake = _FakeGenericCollection(
                [
                    {
                        "_id": ObjectId(),
                        "user_id": str(user_id),
                        "intake_date": "2026-12-17",
                        "meal_type": "breakfast",
                        "food_name": "Oats",
                        "quantity_grams": 80,
                        "calories_consumed": 311.2,
                        "created_at": now,
                    }
                ]
            )
            self.water_logs = _FakeGenericCollection()
            self.activity_logs = _FakeGenericCollection()
            self.weight_logs = _FakeGenericCollection()
            self.grocery_items = _FakeGenericCollection()

    fake_db = _FakeRichAdminDB()
    _patch_user_dbs(monkeypatch, fake_db)

    async def run():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            admin_login = await client.post(
                "/api/v1/auth/login",
                json={"identifier": "admin", "password": "Admin@12345", "login_type": "admin"},
            )
            assert admin_login.status_code == 200
            admin_headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}

            user_login = await client.post(
                "/api/v1/auth/login",
                json={"identifier": "meera_n", "password": "User@12345", "login_type": "user"},
            )
            assert user_login.status_code == 200
            user_headers = {"Authorization": f"Bearer {user_login.json()['access_token']}"}

            # Standard user cannot view admin user details
            forbidden = await client.get(f"/api/v1/admin/users/{user_id}", headers=user_headers)
            assert forbidden.status_code == 403

            detail_res = await client.get(f"/api/v1/admin/users/{user_id}", headers=admin_headers)
            assert detail_res.status_code == 200
            body = detail_res.json()
            assert body["user"]["full_name"] == "Meera Nair"
            assert body["details"]["health_profile"]["dietary_preference"] == "Vegetarian"
            assert body["details"]["health_profile"]["bmi"] == 22.9
            assert body["details"]["wellness_settings"]["water_goal_ml"] == 2500
            assert body["details"]["activity_summary"]["total_diet_plans"] == 1
            assert body["details"]["activity_summary"]["total_intake_logs"] == 1
            assert body["details"]["diet_plans"][0]["duration_days"] == 14
            assert body["details"]["prescriptions"][0]["diagnosis"] == "Mild Anemia"
            assert body["details"]["recent_intake"][0]["food_name"] == "Oats"

    asyncio.run(run())


def test_admin_delete_user_cascades_all_generated_data(monkeypatch, tmp_path):
    from app.tests.test_diet_and_prescriptions import _FakeGenericCollection

    now = datetime.now(timezone.utc)
    admin_id = ObjectId()
    target_uid = ObjectId()
    other_uid = ObjectId()

    monkeypatch.setattr(admin_ep, "UPLOAD_ROOT", tmp_path)
    target_upload_dir = tmp_path / str(target_uid)
    target_upload_dir.mkdir(parents=True, exist_ok=True)
    (target_upload_dir / "rx.pdf").write_bytes(b"%PDF-1.4 sample")

    class _FakeCascadeDB:
        def __init__(self):
            self.users = _FakeUsersCollection(
                [
                    {
                        "_id": admin_id,
                        "full_name": "Admin One",
                        "email": "admin@nutriwise.com",
                        "mobile_number": "9999999999",
                        "username": "admin",
                        "username_lower": "admin",
                        "password_hash": hash_password("Admin@12345"),
                        "role": "admin",
                        "created_at": now,
                        "updated_at": now,
                    },
                    {
                        "_id": target_uid,
                        "full_name": "Target User",
                        "email": "target@example.com",
                        "mobile_number": "9111111111",
                        "username": "target_user",
                        "username_lower": "target_user",
                        "password_hash": hash_password("User@12345"),
                        "role": "user",
                        "created_at": now,
                        "updated_at": now,
                    },
                    {
                        "_id": other_uid,
                        "full_name": "Other User",
                        "email": "other@example.com",
                        "mobile_number": "9222222222",
                        "username": "other_user",
                        "username_lower": "other_user",
                        "password_hash": hash_password("User@12345"),
                        "role": "user",
                        "created_at": now,
                        "updated_at": now,
                    },
                ]
            )
            self.otp_codes = _FakeGenericCollection([{"_id": ObjectId(), "email": "target@example.com", "otp": "123456"}])
            self.health_profiles = _FakeGenericCollection(
                [
                    {"_id": ObjectId(), "user_id": str(target_uid), "dietary_preference": "Vegetarian"},
                    {"_id": ObjectId(), "user_id": str(other_uid), "dietary_preference": "Vegan"},
                ]
            )
            self.prescriptions = _FakeGenericCollection([{"_id": ObjectId(), "user_id": str(target_uid), "file_name": "rx.pdf"}])
            self.prescription_errors = _FakeGenericCollection([{"_id": ObjectId(), "user_id": str(target_uid), "file_name": "bad.jpg"}])
            self.diet_plans = _FakeGenericCollection(
                [
                    {"_id": ObjectId(), "user_id": str(target_uid), "duration_days": 7},
                    {"_id": ObjectId(), "user_id": str(other_uid), "duration_days": 14},
                ]
            )
            self.chat_messages = _FakeGenericCollection([{"_id": ObjectId(), "user_id": str(target_uid), "content": "hi"}])
            self.recommendations = _FakeGenericCollection([{"_id": ObjectId(), "user_id": str(target_uid), "food_name": "Oats"}])
            self.food_intake = _FakeGenericCollection([{"_id": ObjectId(), "user_id": str(target_uid), "food_name": "Oats"}])
            self.meal_plans = _FakeGenericCollection([{"_id": ObjectId(), "user_id": str(target_uid)}])
            self.water_logs = _FakeGenericCollection([{"_id": ObjectId(), "user_id": str(target_uid), "ml_consumed": 500}])
            self.activity_logs = _FakeGenericCollection([{"_id": ObjectId(), "user_id": str(target_uid), "steps": 3000}])
            self.weight_logs = _FakeGenericCollection([{"_id": ObjectId(), "user_id": str(target_uid), "weight_kg": 70}])
            self.grocery_items = _FakeGenericCollection([{"_id": ObjectId(), "user_id": str(target_uid), "name": "Spinach"}])
            self.notifications = _FakeGenericCollection([{"_id": ObjectId(), "user_id": str(target_uid), "title": "Reminder"}])
            self.user_settings = _FakeGenericCollection([{"_id": ObjectId(), "user_id": str(target_uid), "calorie_goal": 2000}])

    fake_db = _FakeCascadeDB()
    _patch_user_dbs(monkeypatch, fake_db)

    async def run():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            login = await client.post(
                "/api/v1/auth/login",
                json={"identifier": "admin", "password": "Admin@12345", "login_type": "admin"},
            )
            assert login.status_code == 200
            headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

            del_res = await client.delete(f"/api/v1/admin/users/{target_uid}", headers=headers)
            assert del_res.status_code == 200
            body = del_res.json()
            assert body["deleted_user_id"] == str(target_uid)
            assert body["deleted_records"]["diet_plans"] == 1
            assert body["deleted_records"]["health_profiles"] == 1
            assert body["deleted_records"]["prescriptions"] == 1
            assert body["deleted_records"]["grocery_items"] == 1

            # Verify target user's records & uploaded directory are gone
            assert await fake_db.users.find_one({"_id": target_uid}) is None
            assert await fake_db.health_profiles.find_one({"user_id": str(target_uid)}) is None
            assert await fake_db.diet_plans.find_one({"user_id": str(target_uid)}) is None
            assert await fake_db.food_intake.find_one({"user_id": str(target_uid)}) is None
            assert await fake_db.water_logs.find_one({"user_id": str(target_uid)}) is None
            assert await fake_db.activity_logs.find_one({"user_id": str(target_uid)}) is None
            assert await fake_db.weight_logs.find_one({"user_id": str(target_uid)}) is None
            assert await fake_db.grocery_items.find_one({"user_id": str(target_uid)}) is None
            assert await fake_db.notifications.find_one({"user_id": str(target_uid)}) is None
            assert await fake_db.user_settings.find_one({"user_id": str(target_uid)}) is None
            assert await fake_db.otp_codes.find_one({"email": "target@example.com"}) is None
            assert not target_upload_dir.exists()

            # Verify other user's records remain untouched
            assert await fake_db.users.find_one({"_id": other_uid}) is not None
            assert await fake_db.health_profiles.find_one({"user_id": str(other_uid)}) is not None
            assert await fake_db.diet_plans.find_one({"user_id": str(other_uid)}) is not None

    asyncio.run(run())


def test_weak_passwords_rejected_for_register_and_reset(monkeypatch):
    fake_db = _FakeUserDB()
    _patch_user_dbs(monkeypatch, fake_db)

    weak_passwords = [
        "Pass1!",       # < 8 chars
        "password@123", # missing uppercase
        "PASSWORD@123", # missing lowercase
        "Password@",    # missing number
        "Password123",  # missing special symbol
        "Password   1", # spaces only, no symbol
    ]

    async def run():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            for weak_pw in weak_passwords:
                reg_res = await client.post(
                    "/api/v1/auth/register",
                    json={
                        "full_name": "Weak Pw User",
                        "email": "weak@example.com",
                        "mobile_number": "9876543210",
                        "password": weak_pw,
                        "confirm_password": weak_pw,
                    },
                )
                assert reg_res.status_code == 422, f"Expected 422 for register password {weak_pw!r}"

                forgot_res = await client.post(
                    "/api/v1/auth/forgot-password",
                    json={
                        "identifier": "weak@example.com",
                        "mobile_number": "9876543210",
                        "new_password": weak_pw,
                        "confirm_password": weak_pw,
                    },
                )
                assert forgot_res.status_code == 422, f"Expected 422 for forgot-password {weak_pw!r}"

                otp_reset_res = await client.post(
                    "/api/v1/auth/forgot-password/reset",
                    json={
                        "identifier": "weak@example.com",
                        "otp": "123456",
                        "new_password": weak_pw,
                        "confirm_password": weak_pw,
                    },
                )
                assert otp_reset_res.status_code == 422, f"Expected 422 for otp-reset {weak_pw!r}"

            assert fake_db.users._items == []

    asyncio.run(run())
