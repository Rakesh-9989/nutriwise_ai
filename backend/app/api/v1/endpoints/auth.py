from datetime import datetime, timezone
import re
import secrets
from fastapi import APIRouter, Depends, HTTPException, status
from app.core.dependencies import get_current_user, serialize_user
from app.core.security import create_access_token, hash_password, verify_password
from app.database.mongodb import get_database
from app.repositories.user_repository import find_duplicate_user, find_user_by_identifier
from app.schemas.auth import ForgotPasswordRequest, LoginRequest, RegisterRequest

router = APIRouter()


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


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register_user(payload: RegisterRequest):
    """Register a new user in MongoDB after checking duplicates and hashing the password."""
    db = get_database()
    username = payload.username or await _derive_unique_username(db, payload.email)
    conflict = await find_duplicate_user(db, payload.email, username)
    if conflict:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=conflict)

    now = datetime.now(timezone.utc)
    user_doc = {
        "full_name": payload.full_name,
        "email": payload.email.strip().lower(),
        "mobile_number": payload.mobile_number,
        "username": username,
        "username_lower": username.lower(),
        "age": payload.age,
        "gender": (payload.gender or "prefer_not_to_say").strip(),
        "password_hash": hash_password(payload.password),
        "role": "user",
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

    return {
        "message": "Registration successful. You can now log in.",
        "user": serialize_user(user_doc),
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


@router.post("/forgot-password")
async def forgot_password(payload: ForgotPasswordRequest):
    """Reset a user's password after verifying email/username and registered mobile number."""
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
