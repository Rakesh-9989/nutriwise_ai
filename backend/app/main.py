import asyncio
from contextlib import asynccontextmanager, suppress
import logging
import mimetypes
import os
from pathlib import Path
from typing import Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from app.core.config import settings
from app.database.indexes import ensure_indexes
from app.database.mongodb import connect_db, close_db, get_database
from app.api.v1.endpoints.wellness import run_due_daily_alert_emails
from app.api.v1.router import api_router

mimetypes.add_type("application/javascript", ".js")
mimetypes.add_type("text/css", ".css")
mimetypes.add_type("image/svg+xml", ".svg")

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

raw_origins = [
    *(part.strip().rstrip("/") for part in (settings.FRONTEND_URL or "").split(",") if part.strip()),
    os.getenv("RENDER_EXTERNAL_URL", "").strip().rstrip("/"),
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:5174",
    "http://127.0.0.1:5174",
]
allowed_origins = list(dict.fromkeys(o for o in raw_origins if o))

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

app.include_router(api_router, prefix="/api/v1")


def _resolve_frontend_dist() -> Path:
    custom = (settings.FRONTEND_DIST_DIR or "").strip()
    if custom:
        return Path(custom).resolve()
    return (Path(__file__).resolve().parents[2] / "frontend" / "dist").resolve()


def _should_serve_spa() -> bool:
    if settings.APP_ENV == "test":
        return False
    return bool(settings.SERVE_FRONTEND) or os.getenv("RENDER", "").lower() == "true"


def _serve_frontend_path(rel_path: str) -> Optional[FileResponse]:
    dist_dir = _resolve_frontend_dist()
    index_file = dist_dir / "index.html"
    if not index_file.is_file():
        return None
    cleaned = rel_path.lstrip("/")
    if cleaned:
        candidate = (dist_dir / cleaned).resolve()
        try:
            is_inside = candidate.is_relative_to(dist_dir)
        except ValueError:
            is_inside = False
        if is_inside and candidate.is_file():
            return FileResponse(candidate)
    return FileResponse(index_file)


@app.get("/")
async def home():
    """Serve built React SPA when enabled for single-server hosting, else service metadata."""
    if _should_serve_spa():
        spa_response = _serve_frontend_path("")
        if spa_response is not None:
            return spa_response
    return {
        "message": "Welcome to NutriWise",
        "status": "running",
    }


@app.get("/health")
async def health():
    """Return application health status."""
    return {"status": "healthy"}


@app.get("/{full_path:path}")
async def serve_spa_fallback(full_path: str):
    """Serve built static assets and React Router fallback routes for single-server hosting."""
    if full_path == "api" or full_path.startswith("api/"):
        raise HTTPException(status_code=404, detail="Not found")
    if _should_serve_spa():
        spa_response = _serve_frontend_path(full_path)
        if spa_response is not None:
            return spa_response
    raise HTTPException(status_code=404, detail="Not found")
