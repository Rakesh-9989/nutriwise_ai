import asyncio
from datetime import datetime, timedelta, timezone
import json
import logging
import re
import httpx

from app.main import app
from app.core import dependencies as deps
from app.core.config import settings
from app.api.v1.endpoints import auth as auth_ep
from app.services import email_service
from app.tests.test_auth_and_dashboards import _FakeUsersCollection
from app.tests.test_diet_and_prescriptions import _FakeGenericCollection


class _FakeOtpCollection(_FakeGenericCollection):
    async def delete_many(self, query):
        before = len(self._items)
        self._items = [
            d for d in self._items if not all(d.get(k) == v for k, v in query.items())
        ]
        return before - len(self._items)


class _FakeOtpDB:
    def __init__(self):
        self.users = _FakeUsersCollection()
        self.otp_codes = _FakeOtpCollection()
        self.health_profiles = _FakeOtpCollection()


def _patch_brevo_http(monkeypatch, handler):
    """Route email_service httpx.AsyncClient calls through a MockTransport handler."""
    transport = httpx.MockTransport(handler)
    real_async_client = httpx.AsyncClient

    def _client_factory(*args, **kwargs):
        if "transport" not in kwargs:
            kwargs["transport"] = transport
        return real_async_client(*args, **kwargs)

    monkeypatch.setattr(email_service.httpx, "AsyncClient", _client_factory)


def _extract_six_digit_otp(text: str) -> str:
    match = re.search(r"OTP Code:\s*(\d{6})", text)
    assert match, f"Expected 6-digit OTP in email payload, got: {text!r}"
    return match.group(1)


def _configure_brevo_env(
    monkeypatch,
    *,
    api_key: str = "xkeysib-test-brevo-key",
    sender_email: str = "verified@nutriwise.test",
    app_env: str = "production",
):
    monkeypatch.setattr(settings, "APP_ENV", app_env)
    monkeypatch.setattr(settings, "OTP_DELIVERY_CHANNEL", "brevo")
    monkeypatch.setattr(settings, "BREVO_API_KEY", api_key)
    monkeypatch.setattr(settings, "BREVO_SENDER_EMAIL", sender_email)
    monkeypatch.setattr(settings, "BREVO_SENDER_NAME", "NutriWise")
    monkeypatch.setattr(settings, "BREVO_API_URL", "https://api.brevo.com/v3/smtp/email")
    # Ensure zero dependency on SMTP_USER / SMTP_PASSWORD when Brevo API mode is active
    monkeypatch.setattr(settings, "SMTP_USER", "")
    monkeypatch.setattr(settings, "SMTP_PASSWORD", "")


def test_brevo_api_otp_delivery_and_full_auth_flow(monkeypatch, caplog):
    fake_db = _FakeOtpDB()
    monkeypatch.setattr(auth_ep, "get_database", lambda: fake_db)
    monkeypatch.setattr(deps, "get_database", lambda: fake_db)
    _configure_brevo_env(monkeypatch, app_env="production")

    captured_requests = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8"))
        captured_requests.append(
            {
                "method": request.method,
                "url": str(request.url),
                "api_key": request.headers.get("api-key"),
                "body": body,
                "otp": _extract_six_digit_otp(body["textContent"]),
            }
        )
        return httpx.Response(201, json={"messageId": f"<msg-{len(captured_requests)}@brevo>"})

    _patch_brevo_http(monkeypatch, handler)

    async def run():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            with caplog.at_level(logging.INFO):
                # 1. Register sends OTP via Brevo API without SMTP_USER
                reg = await client.post(
                    "/api/v1/auth/register",
                    json={
                        "full_name": "Neha Verma",
                        "email": "neha@example.com",
                        "mobile_number": "9876543210",
                        "age": 26,
                        "gender": "female",
                        "password": "Password@123",
                        "confirm_password": "Password@123",
                    },
                )
                assert reg.status_code == 201
                reg_data = reg.json()
                assert reg_data["requires_verification"] is True
                assert "demo_otp" not in reg_data
                assert len(captured_requests) == 1

                req1 = captured_requests[0]
                assert req1["method"] == "POST"
                assert req1["url"] == "https://api.brevo.com/v3/smtp/email"
                assert req1["api_key"] == "xkeysib-test-brevo-key"
                assert req1["body"]["sender"] == {
                    "name": "NutriWise",
                    "email": "verified@nutriwise.test",
                }
                assert req1["body"]["to"] == [{"email": "neha@example.com"}]
                otp1 = req1["otp"]
                assert otp1 not in reg.text
                assert otp1 not in caplog.text

                # 2. Login blocked before verification
                blocked = await client.post(
                    "/api/v1/auth/login",
                    json={
                        "identifier": "neha@example.com",
                        "password": "Password@123",
                        "login_type": "user",
                    },
                )
                assert blocked.status_code == 403
                assert "not verified" in blocked.json()["detail"].lower()

                # 3. Wrong OTP fails
                bad_otp = await client.post(
                    "/api/v1/auth/verify-otp",
                    json={"email": "neha@example.com", "otp": "000000"},
                )
                assert bad_otp.status_code == 400

                # 4. Resend OTP sends fresh code via Brevo API
                resend = await client.post(
                    "/api/v1/auth/resend-otp",
                    json={"email": "neha@example.com"},
                )
                assert resend.status_code == 200
                assert "demo_otp" not in resend.json()
                assert len(captured_requests) == 2
                otp2 = captured_requests[1]["otp"]
                assert otp2 not in resend.text
                assert otp2 not in caplog.text

                # 5. Verify with new OTP and log in
                verify = await client.post(
                    "/api/v1/auth/verify-otp",
                    json={"email": "neha@example.com", "otp": otp2},
                )
                assert verify.status_code == 200

                login_ok = await client.post(
                    "/api/v1/auth/login",
                    json={
                        "identifier": "neha@example.com",
                        "password": "Password@123",
                        "login_type": "user",
                    },
                )
                assert login_ok.status_code == 200

                # 6. Forgot Password via Brevo API OTP
                req_reset = await client.post(
                    "/api/v1/auth/forgot-password/request-otp",
                    json={"identifier": "neha@example.com"},
                )
                assert req_reset.status_code == 200
                assert "demo_otp" not in req_reset.json()
                assert len(captured_requests) == 3
                reset_otp = captured_requests[2]["otp"]
                assert reset_otp not in req_reset.text
                assert reset_otp not in caplog.text

                reset_ok = await client.post(
                    "/api/v1/auth/forgot-password/reset",
                    json={
                        "identifier": "neha@example.com",
                        "otp": reset_otp,
                        "new_password": "UpdatedPassword@123",
                        "confirm_password": "UpdatedPassword@123",
                    },
                )
                assert reset_ok.status_code == 200

                relogin = await client.post(
                    "/api/v1/auth/login",
                    json={
                        "identifier": "neha@example.com",
                        "password": "UpdatedPassword@123",
                        "login_type": "user",
                    },
                )
                assert relogin.status_code == 200

    asyncio.run(run())


def test_brevo_api_missing_config_returns_error_without_demo_otp(monkeypatch):
    fake_db = _FakeOtpDB()
    monkeypatch.setattr(auth_ep, "get_database", lambda: fake_db)
    monkeypatch.setattr(deps, "get_database", lambda: fake_db)
    _configure_brevo_env(monkeypatch, api_key="", sender_email="verified@nutriwise.test")

    async def run():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            res = await client.post(
                "/api/v1/auth/register",
                json={
                    "full_name": "Missing Key",
                    "email": "missing_key@example.com",
                    "mobile_number": "9876543210",
                    "age": 24,
                    "gender": "male",
                    "password": "Password@123",
                    "confirm_password": "Password@123",
                },
            )
            assert res.status_code == 503
            assert "BREVO_API_KEY" in res.json()["detail"]
            assert "demo_otp" not in res.json()
            assert fake_db.users._items == []
            assert fake_db.health_profiles._items == []
            assert fake_db.otp_codes._items == []

            # Also verify missing BREVO_SENDER_EMAIL fails cleanly
            monkeypatch.setattr(settings, "BREVO_API_KEY", "xkeysib-test-brevo-key")
            monkeypatch.setattr(settings, "BREVO_SENDER_EMAIL", "")
            res2 = await client.post(
                "/api/v1/auth/register",
                json={
                    "full_name": "Missing Sender",
                    "email": "missing_sender@example.com",
                    "mobile_number": "9876543210",
                    "age": 24,
                    "gender": "male",
                    "password": "Password@123",
                    "confirm_password": "Password@123",
                },
            )
            assert res2.status_code == 503
            assert "BREVO_SENDER_EMAIL" in res2.json()["detail"]
            assert fake_db.users._items == []

    asyncio.run(run())


def test_brevo_api_delivery_failure_returns_proper_error_and_hides_otp(monkeypatch, caplog):
    fake_db = _FakeOtpDB()
    monkeypatch.setattr(auth_ep, "get_database", lambda: fake_db)
    monkeypatch.setattr(deps, "get_database", lambda: fake_db)
    _configure_brevo_env(monkeypatch, app_env="production")

    def failing_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            401,
            json={"code": "unauthorized", "message": "Key not found"},
        )

    _patch_brevo_http(monkeypatch, failing_handler)

    async def run():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            with caplog.at_level(logging.INFO):
                reg = await client.post(
                    "/api/v1/auth/register",
                    json={
                        "full_name": "Fail User",
                        "email": "fail_delivery@example.com",
                        "mobile_number": "9876543210",
                        "age": 27,
                        "gender": "female",
                        "password": "Password@123",
                        "confirm_password": "Password@123",
                    },
                )
                assert reg.status_code == 502
                detail = reg.json()["detail"]
                assert "authentication failed" in detail.lower()
                assert "demo_otp" not in reg.json()
                assert not re.search(r"\b\d{6}\b", reg.text)
                assert not re.search(r"\b\d{6}\b", caplog.text)
                assert fake_db.users._items == []
                assert fake_db.otp_codes._items == []

    asyncio.run(run())


def test_otp_expiry_and_attempt_limit_preserved(monkeypatch):
    fake_db = _FakeOtpDB()
    monkeypatch.setattr(auth_ep, "get_database", lambda: fake_db)
    monkeypatch.setattr(deps, "get_database", lambda: fake_db)
    _configure_brevo_env(monkeypatch)

    def ok_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(201, json={"messageId": "<ok@brevo>"})

    _patch_brevo_http(monkeypatch, ok_handler)

    async def run():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            reg = await client.post(
                "/api/v1/auth/register",
                json={
                    "full_name": "Limit User",
                    "email": "limit@example.com",
                    "mobile_number": "9876543210",
                    "age": 29,
                    "gender": "male",
                    "password": "Password@123",
                    "confirm_password": "Password@123",
                },
            )
            assert reg.status_code == 201

            # 5 invalid attempts trigger attempt-limit lockout on the 6th check
            for _ in range(5):
                bad = await client.post(
                    "/api/v1/auth/verify-otp",
                    json={"email": "limit@example.com", "otp": "111111"},
                )
                assert bad.status_code == 400
                assert "invalid otp" in bad.json()["detail"].lower()

            locked = await client.post(
                "/api/v1/auth/verify-otp",
                json={"email": "limit@example.com", "otp": "111111"},
            )
            assert locked.status_code == 400
            assert "too many" in locked.json()["detail"].lower()

            # Resend creates a fresh OTP; simulating expiry rejects it
            resend = await client.post(
                "/api/v1/auth/resend-otp",
                json={"email": "limit@example.com"},
            )
            assert resend.status_code == 200
            fake_db.otp_codes._items[0]["expires_at"] = datetime.now(timezone.utc) - timedelta(minutes=1)

            expired = await client.post(
                "/api/v1/auth/verify-otp",
                json={"email": "limit@example.com", "otp": "222222"},
            )
            assert expired.status_code == 400
            assert "expired" in expired.json()["detail"].lower()

    asyncio.run(run())
