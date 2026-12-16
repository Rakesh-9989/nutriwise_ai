from pymongo import AsyncMongoClient
from app.core.config import settings

client = None
db = None


async def connect_db():
    """Connect to MongoDB using PyMongo's AsyncMongoClient and verify connectivity."""
    global client, db
    client = AsyncMongoClient(settings.MONGODB_URI)
    db = client[settings.DATABASE_NAME]
    await client.admin.command("ping")
    print("MongoDB connected successfully")


async def close_db():
    """Close the active MongoDB client connection."""
    global client, db
    if client:
        await client.close()
    client = None
    db = None


def get_database():
    """Return the active MongoDB database handle."""
    if db is None:
        raise RuntimeError("Database is not connected")
    return db
