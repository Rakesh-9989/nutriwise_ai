from datetime import datetime, timezone
import re
import secrets
from fastapi import APIRouter, Depends, HTTPException, status
from app.core.config import settings
from app.core.dependencies import get_current_user, serialize_user
from app.core.security import create_access_token, hash_password, verify_password
from app.database.mongodb import get_database
from app.repositories.otp_repository import (
    create_and_store_otp,
    mask_email,
    verify_and_consume_otp,
)
from app.repositories.user_repository import find_duplicate_user, find_user_by_identifier
from app.schemas.auth import (
    ForgotPasswordOtpRequest,
    ForgotPasswordOtpResetRequest,
    ForgotPasswordRequest,
    LoginRequest,
    RegisterRequest,
    ResendOtpRequest,
    VerifyOtpRequest,
)
from app.services.email_service import (
    EmailDeliveryConfigError,
    EmailDeliveryError,
    send_otp_email,
)

router = APIRouter()


def _otp_required() -> bool:
    """Require email OTP verification when an OTP delivery channel or key is active."""
    channel = (settings.OTP_DELIVERY_CHANNEL or "").strip().lower()
    if channel in {"brevo", "smtp"}:
        return True
    return bool(settings.BREVO_API_KEY.strip() or settings.SMTP_PASSWORD.strip())


async def _derive_unique_username(db, email: str) -> str:
    """Derive a clean unique username from an email address if not provided."""
    base = re.sub(r"[^a-zA-Z0-9_.]", "_", email.split("@")[0])[:20].strip("_.") or "user"
    if len(base) < 3:
        base = f"{base}_usr"
    candidate = base
    for _ in range(5):
        existing = await db.users.find_one({"username_lower": candidate.lower()})
        if not existing:
            return candidate
        candidate = f"{base[:18]}_{secrets.token_hex(2)}"
    return f"user_{secrets.token_hex(4)}"


async def _dispatch_otp(db, email: str, purpose: str) -> None:
    """Create an OTP in MongoDB and deliver it via the configured email provider."""
    normalized_email = email.strip().lower()
    otp_code = await create_and_store_otp(db, normalized_email, purpose)
    try:
        await send_otp_email(normalized_email, otp_code, purpose)
    except EmailDeliveryConfigError as exc:
        await db.otp_codes.delete_many({"email": normalized_email, "purpose": purpose})
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except EmailDeliveryError as exc:
        await db.otp_codes.delete_many({"email": normalized_email, "purpose": purpose})
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        await db.otp_codes.delete_many({"email": normalized_email, "purpose": purpose})
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Failed to send OTP email. Please try again later.",
        ) from exc


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register_user(payload: RegisterRequest):
    """Register a new user in MongoDB and send an email verification OTP when SMTP is active."""
    db = get_database()
    normalized_email = payload.email.strip().lower()
    username = payload.username or await _derive_unique_username(db, normalized_email)
    conflict = await find_duplicate_user(db, normalized_email, username)
    if conflict:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=conflict)

    requires_verification = _otp_required()
    now = datetime.now(timezone.utc)
    user_doc = {
        "full_name": payload.full_name,
        "email": normalized_email,
        "mobile_number": payload.mobile_number,
        "username": username,
        "username_lower": username.lower(),
        "age": payload.age,
        "gender": (payload.gender or "prefer_not_to_say").strip(),
        "password_hash": hash_password(payload.password),
        "role": "user",
        "is_verified": not requires_verification,
        "created_at": now,
        "updated_at": now,
    }
    result = await db.users.insert_one(user_doc)
    user_doc["_id"] = result.inserted_id

    if hasattr(db, "health_profiles"):
        await db.health_profiles.update_one(
            {"user_id": str(result.inserted_id)},
            {
                "$setOnInsert": {
                    "user_id": str(result.inserted_id),
                    "age": payload.age,
                    "gender": (payload.gender or "prefer_not_to_say").strip(),
                    "health_conditions": [],
                    "allergies": [],
                    "avoided_foods": [],
                    "dietary_preference": "Vegetarian",
                    "health_concerns": "",
                    "other_notes": "",
                    "updated_at": now,
                }
            },
            upsert=True,
        )

    if requires_verification:
        try:
            await _dispatch_otp(db, normalized_email, "verify_email")
        except HTTPException:
            # Clean up pending unverified user if email delivery could not send
            await db.users.delete_one({"_id": result.inserted_id})
            if hasattr(db, "health_profiles"):
                await db.health_profiles.delete_many({"user_id": str(result.inserted_id)})
            raise

        return {
            "message": f"OTP sent to {mask_email(normalized_email)}. Enter the 6-digit code to verify your account.",
            "requires_verification": True,
            "email": normalized_email,
            "user": serialize_user(user_doc),
        }

    return {
        "message": "Registration successful. You can now log in.",
        "requires_verification": False,
        "email": normalized_email,
        "user": serialize_user(user_doc),
    }


@router.post("/verify-otp")
async def verify_registration_otp(payload: VerifyOtpRequest):
    """Verify a user's 6-digit registration OTP and activate their account."""
    db = get_database()
    normalized_email = payload.email.strip().lower()
    user = await db.users.find_one({"email": normalized_email})
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No account found for this email address.",
        )

    ok, msg = await verify_and_consume_otp(db, normalized_email, "verify_email", payload.otp)
    if not ok:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=msg)

    await db.users.update_one(
        {"_id": user["_id"]},
        {"$set": {"is_verified": True, "updated_at": datetime.now(timezone.utc)}},
    )
    return {"message": "Email verified successfully! You can now log in."}


@router.post("/resend-otp")
async def resend_verification_otp(payload: ResendOtpRequest):
    """Resend a fresh 6-digit verification OTP to an unverified user's email."""
    db = get_database()
    normalized_email = payload.email.strip().lower()
    user = await db.users.find_one({"email": normalized_email})
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No account found for this email address.",
        )
    if user.get("is_verified") is True:
        return {"message": "This email is already verified. Please log in."}

    await _dispatch_otp(db, normalized_email, "verify_email")
    return {
        "message": f"A new verification OTP has been sent to {mask_email(normalized_email)}."
    }


@router.post("/login")
async def login_user(payload: LoginRequest):
    """Authenticate a User or Admin against MongoDB and issue a JWT token."""
    db = get_database()
    user = await find_user_by_identifier(db, payload.identifier)
    if not user or not verify_password(payload.password, user.get("password_hash", "")):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email/username or password.",
        )

    role = user.get("role", "user")
    if payload.login_type == "admin" and role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied. Only authorized administrators can log in here.",
        )
    if payload.login_type == "user" and role == "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator accounts must sign in using Admin Login.",
        )
    if user.get("is_verified") is False:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Email not verified. Please verify using the OTP sent to {user.get('email')}.",
        )

    token = create_access_token(
        user_id=str(user["_id"]),
        role=role,
        username=user.get("username", user.get("email", "")),
    )
    return {
        "message": "Login successful.",
        "access_token": token,
        "token_type": "bearer",
        "user": serialize_user(user),
    }


@router.post("/forgot-password/request-otp")
async def request_forgot_password_otp(payload: ForgotPasswordOtpRequest):
    """Send a 6-digit password-reset OTP to the user's registered email address."""
    db = get_database()
    user = await find_user_by_identifier(db, payload.identifier)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No account matched the provided email or username.",
        )

    email = user["email"]
    await _dispatch_otp(db, email, "reset_password")
    return {
        "message": f"Password reset OTP sent to {mask_email(email)}.",
        "email": email,
    }


@router.post("/forgot-password/reset")
async def reset_password_with_otp(payload: ForgotPasswordOtpResetRequest):
    """Verify the email OTP and update the user's password in MongoDB."""
    db = get_database()
    user = await find_user_by_identifier(db, payload.identifier)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No account matched the provided email or username.",
        )

    ok, msg = await verify_and_consume_otp(db, user["email"], "reset_password", payload.otp)
    if not ok:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=msg)

    await db.users.update_one(
        {"_id": user["_id"]},
        {
            "$set": {
                "password_hash": hash_password(payload.new_password),
                "is_verified": True,
                "updated_at": datetime.now(timezone.utc),
            }
        },
    )
    return {"message": "Password reset successful. Please log in with your new password."}


@router.post("/forgot-password")
async def forgot_password(payload: ForgotPasswordRequest):
    """Legacy mobile-verified password reset endpoint."""
    db = get_database()
    user = await find_user_by_identifier(db, payload.identifier)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No account matched the provided email or username.",
        )

    stored_digits = re.sub(r"\D", "", user.get("mobile_number", ""))
    provided_digits = re.sub(r"\D", "", payload.mobile_number)
    if not stored_digits or stored_digits != provided_digits:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Mobile number does not match our records.",
        )

    await db.users.update_one(
        {"_id": user["_id"]},
        {
            "$set": {
                "password_hash": hash_password(payload.new_password),
                "updated_at": datetime.now(timezone.utc),
            }
        },
    )
    return {"message": "Password reset successful. Please log in with your new password."}


@router.get("/me")
async def get_authenticated_me(current_user: dict = Depends(get_current_user)):
    """Return the currently authenticated user's profile."""
    return {"user": serialize_user(current_user)}
