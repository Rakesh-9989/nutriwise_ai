import asyncio
from datetime import datetime, timezone
from bson import ObjectId
import httpx

from app.main import app
from app.core import dependencies as deps
from app.core.security import hash_password
from app.api.v1.endpoints import auth as auth_ep
from app.api.v1.endpoints import wellness as wellness_ep
from app.tests.test_auth_and_dashboards import _FakeUsersCollection
from app.tests.test_diet_and_prescriptions import _FakeGenericCollection


class _FakeWellnessDB:
    def __init__(self):
        self.users = _FakeUsersCollection()
        self.health_profiles = _FakeGenericCollection()
        self.diet_plans = _FakeGenericCollection()
        self.food_intake = _FakeGenericCollection()
        self.water_logs = _FakeGenericCollection()
        self.activity_logs = _FakeGenericCollection()
        self.weight_logs = _FakeGenericCollection()
        self.grocery_items = _FakeGenericCollection()
        self.notifications = _FakeGenericCollection()
        self.user_settings = _FakeGenericCollection()


def test_wellness_12_module_endpoints_end_to_end(monkeypatch):
    fake_db = _FakeWellnessDB()
    for module in (deps, auth_ep, wellness_ep):
        monkeypatch.setattr(module, "get_database", lambda: fake_db)

    async def scenario():
        uid = ObjectId()
        admin_id = ObjectId()
        await fake_db.users.insert_one(
            {
                "_id": admin_id,
                "full_name": "Admin User",
                "email": "admin@nutriwise.com",
                "mobile_number": "9999999999",
                "username": "adminuser",
                "username_lower": "adminuser",
                "password_hash": hash_password("Admin@12345"),
                "role": "admin",
                "email_verified": True,
                "created_at": datetime.now(timezone.utc),
            }
        )
        await fake_db.users.insert_one(
            {
                "_id": uid,
                "full_name": "Aarav Verma",
                "email": "aarav@example.com",
                "mobile_number": "9876543210",
                "username": "aaravv",
                "username_lower": "aaravv",
                "password_hash": hash_password("Password@123"),
                "role": "user",
                "email_verified": True,
                "created_at": datetime.now(timezone.utc),
            }
        )

        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            login_res = await client.post(
                "/api/v1/auth/login",
                json={"identifier": "aarav@example.com", "password": "Password@123", "login_type": "user"},
            )
            assert login_res.status_code == 200
            token = login_res.json()["access_token"]
            headers = {"Authorization": f"Bearer {token}"}

            user_id = str(uid)
            await fake_db.health_profiles.insert_one(
                {
                    "_id": ObjectId(),
                    "user_id": user_id,
                    "age": 30,
                    "gender": "male",
                    "height_cm": 175.0,
                    "weight_kg": 76.0,
                    "bmi": 24.8,
                    "calorie_goal": 2100,
                    "dietary_preference": "Vegetarian",
                }
            )
            await fake_db.diet_plans.insert_one(
                {
                    "_id": ObjectId(),
                    "user_id": user_id,
                    "duration_days": 7,
                    "dietary_preference": "Vegetarian",
                    "recommended_foods": ["Oats porridge", "Spinach greens", "Almonds"],
                    "adherence_summary": {"adherence_percent": 85, "followed_days": 6, "total_target_days": 7},
                    "schedule": [
                        {
                            "day": 1,
                            "breakfast": {"food_name": "Oats porridge with chia", "quantity": "1 bowl", "nutrition": "310 kcal"},
                            "lunch": {"food_name": "Roti with dal and spinach", "quantity": "2 rotis", "nutrition": "450 kcal"},
                            "dinner": {"food_name": "Vegetable khichdi", "quantity": "1 bowl", "nutrition": "340 kcal"},
                            "snack": {"food_name": "Roasted makhana", "quantity": "30g", "nutrition": "110 kcal"},
                        }
                    ],
                    "created_at": datetime.now(timezone.utc),
                }
            )

            # 1. Overview (Macronutrients, Water, Fitness, Weight, Analytics, Settings, Notifications)
            ov_res = await client.get("/api/v1/wellness/overview", headers=headers)
            assert ov_res.status_code == 200
            ov = ov_res.json()
            assert ov["macros"]["calorie_goal"] == 2100
            assert ov["unread_notifications"] >= 1

            # 2. Water Intake adjustments
            w1 = await client.post("/api/v1/wellness/water/log", headers=headers, json={"ml_delta": 500, "goal_ml": 2500})
            assert w1.status_code == 200
            assert w1.json()["water"]["ml_consumed"] == 500
            assert w1.json()["water"]["glasses_consumed"] == 2.0

            # 3. Fitness & Activity logging + deletion
            act_res = await client.post(
                "/api/v1/wellness/fitness",
                headers=headers,
                json={"workout_type": "Walking", "duration_minutes": 35, "steps": 4200},
            )
            assert act_res.status_code == 201
            assert act_res.json()["fitness"]["steps"] == 4200
            assert act_res.json()["fitness"]["calories_burned"] > 0
            act_id = act_res.json()["entry"]["id"]

            del_act = await client.delete(f"/api/v1/wellness/fitness/{act_id}", headers=headers)
            assert del_act.status_code == 200

            # 4. Weight Management & BMI recalculation
            wt_res = await client.post(
                "/api/v1/wellness/weight",
                headers=headers,
                json={"weight_kg": 74.5, "target_weight_kg": 71.0, "height_cm": 175.0, "note": "Morning check"},
            )
            assert wt_res.status_code == 201
            assert wt_res.json()["weight"]["current_weight_kg"] == 74.5
            assert wt_res.json()["weight"]["target_weight_kg"] == 71.0
            assert wt_res.json()["weight"]["bmi"] == 24.3

            # 5. Smart Grocery List (generate from plan, manual add, toggle, clear checked)
            gen_groc = await client.post("/api/v1/wellness/grocery/from-plan", headers=headers)
            assert gen_groc.status_code == 200
            assert len(gen_groc.json()["items"]) >= 4

            add_groc = await client.post(
                "/api/v1/wellness/grocery",
                headers=headers,
                json={"name": "Fresh Broccoli", "category": "Produce", "quantity": "2 heads", "estimated_price": 90},
            )
            assert add_groc.status_code == 201
            broc_id = add_groc.json()["item"]["id"]

            tog_groc = await client.patch(f"/api/v1/wellness/grocery/{broc_id}", headers=headers, json={"checked": True})
            assert tog_groc.status_code == 200
            assert any(i["id"] == broc_id and i["checked"] is True for i in tog_groc.json()["items"])

            clr_groc = await client.delete("/api/v1/wellness/grocery/clear-checked", headers=headers)
            assert clr_groc.status_code == 200
            assert all(i["id"] != broc_id for i in clr_groc.json()["items"])

            # 6. Notifications (sync + mark all read)
            sync_n = await client.post("/api/v1/wellness/notifications/sync", headers=headers)
            assert sync_n.status_code == 200
            read_n = await client.post("/api/v1/wellness/notifications/mark-all-read", headers=headers)
            assert read_n.status_code == 200
            assert read_n.json()["unread_count"] == 0

            # 7. Settings update
            set_res = await client.put(
                "/api/v1/wellness/settings",
                headers=headers,
                json={
                    "calorie_goal": 2250,
                    "protein_goal_g": 135,
                    "water_goal_ml": 3000,
                    "steps_goal": 10000,
                    "meal_reminders": True,
                    "water_alerts": True,
                    "activity_reminders": False,
                    "goal_updates": True,
                    "reminder_frequency_min": 60,
                },
            )
            assert set_res.status_code == 200
            assert set_res.json()["settings"]["calorie_goal"] == 2250
            assert set_res.json()["settings"]["steps_goal"] == 10000

            # 8. Reports (PDF and CSV downloads)
            pdf_res = await client.get("/api/v1/wellness/report/pdf", headers=headers)
            assert pdf_res.status_code == 200
            assert pdf_res.headers["content-type"].startswith("application/pdf")
            assert pdf_res.content[:4] == b"%PDF"

            csv_res = await client.get("/api/v1/wellness/report/csv", headers=headers)
            assert csv_res.status_code == 200
            assert "Calories Consumed (kcal)" in csv_res.text

    asyncio.run(scenario())


def test_diet_plan_and_daily_alert_email_delivery(monkeypatch):
    import base64
    import json
    from app.api.v1.endpoints import admin as admin_ep
    from app.api.v1.endpoints import diet_plans as diet_ep
    from app.api.v1.endpoints import profiles as profiles_ep
    from app.core.config import settings
    from app.services import email_service

    class _FakeEmailWellnessDB(_FakeWellnessDB):
        def __init__(self):
            super().__init__()
            self.foods = _FakeGenericCollection()
            self.prescriptions = _FakeGenericCollection()

    fake_db = _FakeEmailWellnessDB()
    for module in (deps, auth_ep, wellness_ep, diet_ep, admin_ep, profiles_ep):
        monkeypatch.setattr(module, "get_database", lambda: fake_db)

    monkeypatch.setattr(settings, "OTP_DELIVERY_CHANNEL", "brevo")
    monkeypatch.setattr(settings, "BREVO_API_KEY", "xkeysib-test-key")
    monkeypatch.setattr(settings, "BREVO_SENDER_EMAIL", "sender@nutriwise.test")
    monkeypatch.setattr(settings, "BREVO_SENDER_NAME", "NutriWise")
    monkeypatch.setattr(settings, "BREVO_API_URL", "https://api.brevo.com/v3/smtp/email")

    sent_emails = []

    def handler(request: httpx.Request) -> httpx.Response:
        sent_emails.append(json.loads(request.content.decode("utf-8")))
        return httpx.Response(201, json={"messageId": f"<email-{len(sent_emails)}@brevo>"})

    transport = httpx.MockTransport(handler)
    real_async_client = httpx.AsyncClient
    monkeypatch.setattr(
        email_service.httpx,
        "AsyncClient",
        lambda *args, **kwargs: real_async_client(*args, **{**kwargs, "transport": kwargs.get("transport", transport)}),
    )

    async def scenario():
        uid = ObjectId()
        admin_id = ObjectId()
        await fake_db.users.insert_one(
            {
                "_id": admin_id,
                "full_name": "Admin User",
                "email": "admin@nutriwise.com",
                "mobile_number": "9999999999",
                "username": "adminuser",
                "username_lower": "adminuser",
                "password_hash": hash_password("Admin@12345"),
                "role": "admin",
                "email_verified": True,
                "created_at": datetime.now(timezone.utc),
            }
        )
        await fake_db.users.insert_one(
            {
                "_id": uid,
                "full_name": "Riya Singh",
                "email": "riya@example.com",
                "mobile_number": "9876543210",
                "username": "riyasingh",
                "username_lower": "riyasingh",
                "password_hash": hash_password("Password@123"),
                "role": "user",
                "email_verified": True,
                "created_at": datetime.now(timezone.utc),
            }
        )
        await fake_db.health_profiles.insert_one(
            {
                "_id": ObjectId(),
                "user_id": str(uid),
                "dietary_preference": "Vegetarian",
                "health_conditions": ["Type 2 Diabetes"],
                "allergies": [],
                "avoided_foods": [],
                "calorie_goal": 1950,
            }
        )
        await fake_db.user_settings.insert_one(
            {
                "_id": ObjectId(),
                "user_id": str(uid),
                "email_diet_plan_on_generate": True,
                "email_daily_alerts": True,
                "daily_alert_time": "00:00",
            }
        )

        api_transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=api_transport, base_url="http://test") as client:
            login_res = await client.post(
                "/api/v1/auth/login",
                json={"identifier": "riya@example.com", "password": "Password@123", "login_type": "user"},
            )
            assert login_res.status_code == 200
            headers = {"Authorization": f"Bearer {login_res.json()['access_token']}"}

            # 1. Generating diet plan auto-emails the plan + PDF attachment to the user's inbox
            gen_res = await client.post(
                "/api/v1/diet-plans/generate",
                headers=headers,
                json={"duration_mode": "custom", "duration_days": 7, "user_requirement": "Control blood sugar"},
            )
            assert gen_res.status_code == 201
            assert gen_res.json()["email_sent"] is True
            plan_id = gen_res.json()["plan"]["id"]
            assert len(sent_emails) == 1
            assert sent_emails[0]["to"][0]["email"] == "riya@example.com"
            assert "7-Day Vegetarian Diet Plan" in sent_emails[0]["subject"]
            assert sent_emails[0]["attachment"][0]["name"] == "nutriwise-diet-plan-7days.pdf"
            assert base64.b64decode(sent_emails[0]["attachment"][0]["content"])[:4] == b"%PDF"

            # 2. Explicit re-send of saved diet plan email works
            resend_res = await client.post(f"/api/v1/diet-plans/{plan_id}/send-email", headers=headers)
            assert resend_res.status_code == 200
            assert len(sent_emails) == 2

            # 3. Daily Alert email endpoint delivers calories/water/steps/meals + Diet Plan PDF
            alert_res = await client.post("/api/v1/wellness/alerts/send-email", headers=headers)
            assert alert_res.status_code == 200
            assert len(sent_emails) == 3
            assert "NutriWise Daily Diet Plan" in sent_emails[2]["subject"]
            assert "Day 1" in sent_emails[2]["htmlContent"]
            assert sent_emails[2]["attachment"][0]["name"] == "nutriwise-diet-plan-7days.pdf"
            assert base64.b64decode(sent_emails[2]["attachment"][0]["content"])[:4] == b"%PDF"

            # 4. Daily check-in generates Day 2 and emails the updated diet plan
            checkin_res = await client.post(
                f"/api/v1/diet-plans/{plan_id}/daily-checkin",
                headers=headers,
                json={"day": 1, "followed": True, "reason": ""},
            )
            assert checkin_res.status_code == 200
            assert checkin_res.json()["email_sent"] is True
            assert len(checkin_res.json()["plan"]["schedule"]) == 2
            assert len(sent_emails) == 4
            assert "Day 2" in sent_emails[3]["htmlContent"]

            # 5. Scheduled daily sweep respects last_alert_email_date deduplication and fires when reset
            assert await wellness_ep.run_due_daily_alert_emails(fake_db) == 0
            await fake_db.user_settings.update_one({"user_id": str(uid)}, {"$set": {"last_alert_email_date": "2020-01-01"}})
            assert await wellness_ep.run_due_daily_alert_emails(fake_db) == 1
            assert len(sent_emails) == 5

            # 6. Admin endpoints can send Diet Plan & Daily Alert emails to a user (non-admin denied)
            denied = await client.post(f"/api/v1/admin/users/{uid}/send-daily-alert-email", headers=headers)
            assert denied.status_code == 403

            admin_login = await client.post(
                "/api/v1/auth/login",
                json={"identifier": "adminuser", "password": "Admin@12345", "login_type": "admin"},
            )
            assert admin_login.status_code == 200
            admin_headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}

            adm_alert = await client.post(
                f"/api/v1/admin/users/{uid}/send-daily-alert-email",
                headers=admin_headers,
            )
            assert adm_alert.status_code == 200
            assert len(sent_emails) == 6

            adm_latest_plan = await client.post(
                f"/api/v1/admin/users/{uid}/send-diet-plan-email",
                headers=admin_headers,
            )
            assert adm_latest_plan.status_code == 200
            assert len(sent_emails) == 7

            adm_specific_plan = await client.post(
                f"/api/v1/admin/diet-plans/{plan_id}/send-email",
                headers=admin_headers,
            )
            assert adm_specific_plan.status_code == 200
            assert len(sent_emails) == 8

            # 7. Saving Health Information auto-emails the Health Profile summary; send_email=false skips duplicate
            hp_save = await client.put(
                "/api/v1/profiles/me",
                headers=headers,
                json={
                    "age": 31,
                    "gender": "female",
                    "height_cm": 164,
                    "weight_kg": 62,
                    "activity_level": "moderate",
                    "health_conditions": ["Type 2 Diabetes"],
                    "allergies": ["peanuts"],
                    "avoided_foods": ["white sugar"],
                    "dietary_preference": "Vegetarian",
                    "health_concerns": "Control blood sugar",
                    "other_notes": "Morning walk 30m",
                },
            )
            assert hp_save.status_code == 200
            assert hp_save.json()["email_sent"] is True
            assert len(sent_emails) == 9
            assert "Health Information Saved" in sent_emails[8]["subject"]
            assert "Type 2 Diabetes" in sent_emails[8]["htmlContent"]
            assert "peanuts" in sent_emails[8]["htmlContent"]

            hp_skip = await client.put(
                "/api/v1/profiles/me?send_email=false",
                headers=headers,
                json={
                    "age": 31,
                    "gender": "female",
                    "dietary_preference": "Vegetarian",
                },
            )
            assert hp_skip.status_code == 200
            assert hp_skip.json()["email_sent"] is False
            assert hp_skip.json()["email_status"] == "skipped"
            assert len(sent_emails) == 9

    asyncio.run(scenario())
