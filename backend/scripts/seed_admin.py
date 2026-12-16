import asyncio
from datetime import datetime, timezone
import os
from app.core.security import hash_password
from app.database.indexes import ensure_indexes
from app.database.mongodb import close_db, connect_db, get_database


async def seed_admin():
    """Ensure an initial administrator account exists in MongoDB."""
    email = os.getenv("SEED_ADMIN_EMAIL", "admin@nutriwise.com").strip().lower()
    username = os.getenv("SEED_ADMIN_USERNAME", "admin").strip()
    password = os.getenv("SEED_ADMIN_PASSWORD", "Admin@12345")
    full_name = os.getenv("SEED_ADMIN_NAME", "NutriWise Administrator")
    mobile = os.getenv("SEED_ADMIN_MOBILE", "+910000000000")

    await connect_db()
    try:
        db = get_database()
        await ensure_indexes(db)
        existing = await db.users.find_one({"$or": [{"email": email}, {"username_lower": username.lower()}]})
        if existing:
            print(f"Admin account already exists: {existing.get('email')} ({existing.get('username')})")
            return

        now = datetime.now(timezone.utc)
        await db.users.insert_one(
            {
                "full_name": full_name,
                "email": email,
                "mobile_number": mobile,
                "username": username,
                "username_lower": username.lower(),
                "password_hash": hash_password(password),
                "role": "admin",
                "created_at": now,
                "updated_at": now,
            }
        )
        print(f"Created initial admin account: email={email}, username={username}")
    finally:
        await close_db()


if __name__ == "__main__":
    asyncio.run(seed_admin())
