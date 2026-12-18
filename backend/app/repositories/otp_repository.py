from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import secrets
from typing import Tuple
from app.core.config import settings


def generate_otp_code() -> str:
    """Generate a cryptographically random 6-digit numeric OTP."""
    return f"{secrets.randbelow(900000) + 100000}"


def hash_otp(email: str, purpose: str, otp_code: str) -> str:
    """Compute a keyed HMAC-SHA256 digest for an OTP code."""
    msg = f"{email.strip().lower()}:{purpose}:{otp_code.strip()}".encode("utf-8")
    key = settings.JWT_SECRET.encode("utf-8")
    return hmac.new(key, msg, hashlib.sha256).hexdigest()


async def create_and_store_otp(db, email: str, purpose: str) -> str:
    """Replace any active OTP for (email, purpose) and return the new plain 6-digit code."""
    normalized_email = email.strip().lower()
    otp_code = generate_otp_code()
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(minutes=settings.OTP_EXPIRE_MINUTES)

    await db.otp_codes.delete_many({"email": normalized_email, "purpose": purpose})
    await db.otp_codes.insert_one(
        {
            "email": normalized_email,
            "purpose": purpose,
            "otp_hash": hash_otp(normalized_email, purpose, otp_code),
            "attempts": 0,
            "expires_at": expires_at,
            "created_at": now,
        }
    )
    return otp_code


async def verify_and_consume_otp(
    db, email: str, purpose: str, otp_code: str
) -> Tuple[bool, str]:
    """Validate an OTP from MongoDB, enforcing expiry and max-attempt limits."""
    normalized_email = email.strip().lower()
    record = await db.otp_codes.find_one({"email": normalized_email, "purpose": purpose})
    if not record:
        return False, "No active OTP found. Please request a new OTP."

    now = datetime.now(timezone.utc)
    expires_at = record.get("expires_at")
    if expires_at is not None:
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        if now > expires_at:
            await db.otp_codes.delete_many({"email": normalized_email, "purpose": purpose})
            return False, "OTP has expired. Please request a new OTP."

    attempts = int(record.get("attempts") or 0)
    if attempts >= 5:
        await db.otp_codes.delete_many({"email": normalized_email, "purpose": purpose})
        return False, "Too many invalid OTP attempts. Please request a new OTP."

    expected_hash = record.get("otp_hash", "")
    provided_hash = hash_otp(normalized_email, purpose, otp_code)
    if not hmac.compare_digest(expected_hash, provided_hash):
        await db.otp_codes.update_one(
            {"_id": record["_id"]},
            {"$set": {"attempts": attempts + 1}},
        )
        return False, "Invalid OTP code. Please check your email and try again."

    await db.otp_codes.delete_many({"email": normalized_email, "purpose": purpose})
    return True, "OTP verified."


def mask_email(email: str) -> str:
    """Mask an email address for UI feedback (e.g. ra***@gmail.com)."""
    local, _, domain = email.partition("@")
    if len(local) <= 2:
        masked_local = local[:1] + "***"
    else:
        masked_local = local[:2] + "***"
    return f"{masked_local}@{domain}" if domain else masked_local
