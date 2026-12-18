import asyncio
from contextlib import asynccontextmanager, suppress
import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.database.indexes import ensure_indexes
from app.database.mongodb import connect_db, close_db, get_database
from app.api.v1.endpoints.wellness import run_due_daily_alert_emails
from app.api.v1.router import api_router

logger = logging.getLogger(__name__)


async def _daily_alert_scheduler():
    """Periodically dispatch scheduled daily nutrition & meal alerts when configured."""
    delay_seconds = 15
    while True:
        try:
            await asyncio.sleep(delay_seconds)
            delay_seconds = 60
            if settings.APP_ENV == "test":
                continue
            has_brevo = bool((settings.BREVO_API_KEY or "").strip())
            has_smtp = bool(
                (settings.SMTP_USER or "").strip() and (settings.SMTP_PASSWORD or "").strip()
            )
            if has_brevo or has_smtp:
                sent = await run_due_daily_alert_emails(get_database())
                if sent:
                    logger.info("Scheduled daily alert sweep delivered %s email(s).", sent)
        except asyncio.CancelledError:
            break
        except Exception as exc:
            logger.warning("Daily alert scheduler iteration failed: %s", exc)
            continue


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage MongoDB lifecycle and daily email alert scheduler on FastAPI startup/shutdown."""
    await connect_db()
    await ensure_indexes(get_database())
    scheduler_task = asyncio.create_task(_daily_alert_scheduler())
    try:
        yield
    finally:
        scheduler_task.cancel()
        with suppress(asyncio.CancelledError):
            await scheduler_task
        await close_db()


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    lifespan=lifespan,
)

allowed_origins = list(
    dict.fromkeys(
        [
            settings.FRONTEND_URL,
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:5174",
            "http://127.0.0.1:5174",
        ]
    )
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

app.include_router(api_router, prefix="/api/v1")


@app.get("/")
async def home():
    """Return service metadata."""
    return {
        "message": "Welcome to NutriWise",
        "status": "running",
    }


@app.get("/health")
async def health():
    """Return application health status."""
    return {"status": "healthy"}
