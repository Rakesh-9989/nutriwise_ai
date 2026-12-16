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
                    "password": "Password123",
                    "confirm_password": "Password123",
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
                    "password": "Password123",
                    "confirm_password": "Password123",
                },
            )
            assert dup_res.status_code == 409

            # 3. Standard user cannot log in via admin mode
            admin_attempt = await client.post(
                "/api/v1/auth/login",
                json={
                    "identifier": "priya_s",
                    "password": "Password123",
                    "login_type": "admin",
                },
            )
            assert admin_attempt.status_code == 403

            # 4. User login succeeds
            login_res = await client.post(
                "/api/v1/auth/login",
                json={
                    "identifier": "priya_s",
                    "password": "Password123",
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
                    "new_password": "NewPassword123",
                    "confirm_password": "NewPassword123",
                },
            )
            assert reset_res.status_code == 200

            relogin_res = await client.post(
                "/api/v1/auth/login",
                json={
                    "identifier": "priya@example.com",
                    "password": "NewPassword123",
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
