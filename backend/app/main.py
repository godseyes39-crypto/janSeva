from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.database import Base, SessionLocal, engine
from app.routers import admin, analytics, auth, grievances, notifications, officer
from app.services.sla import run_sla_sweep

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
settings = get_settings()


async def _sla_worker() -> None:
    while True:
        await asyncio.sleep(settings.sla_worker_interval_seconds)
        db = SessionLocal()
        try:
            summary = await asyncio.to_thread(run_sla_sweep, db)
            if summary["escalated"]:
                logger.info("SLA sweep escalated %s grievances", summary["escalated"])
        except Exception:  # pragma: no cover - background resilience
            logger.exception("SLA sweep failed")
        finally:
            db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    task = asyncio.create_task(_sla_worker()) if settings.sla_worker_enabled else None
    yield
    if task:
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task


app = FastAPI(
    title="JanSeva AI",
    description=(
        "AI-based multilingual citizen grievance analysis and automatic routing "
        "for government departments."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for router in (auth.router, grievances.router, officer.router, admin.router, analytics.router,
               notifications.router):
    app.include_router(router, prefix=settings.api_prefix)

settings.storage_dir.mkdir(parents=True, exist_ok=True)
app.mount("/media", StaticFiles(directory=settings.storage_dir), name="media")


@app.get("/health", tags=["system"])
def health() -> dict:
    return {"status": "ok", "ai_provider": settings.ai_provider}
