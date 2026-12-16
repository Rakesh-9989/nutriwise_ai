from typing import Optional
from bson import ObjectId


async def find_user_by_identifier(db, identifier: str) -> Optional[dict]:
    """Find a user by case-insensitive email or username."""
    normalized = identifier.strip().lower()
    return await db.users.find_one(
        {
            "$or": [
                {"email": normalized},
                {"username_lower": normalized},
                {"username": identifier.strip()},
            ]
        }
    )


async def find_duplicate_user(
    db,
    email: str,
    username: str,
    exclude_user_id: Optional[ObjectId] = None,
) -> Optional[str]:
    """Return a conflict message if email or username already belongs to another user."""
    email_lower = email.strip().lower()
    username_lower = username.strip().lower()

    email_query = {"email": email_lower}
    username_query = {
        "$or": [
            {"username_lower": username_lower},
            {"username": username.strip()},
        ]
    }
    if exclude_user_id is not None:
        email_query["_id"] = {"$ne": exclude_user_id}
        username_query["_id"] = {"$ne": exclude_user_id}

    if await db.users.find_one(email_query):
        return "Email address is already registered."
    if await db.users.find_one(username_query):
        return "Username is already taken."
    return None
