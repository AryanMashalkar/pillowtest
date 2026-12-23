"""Application factory."""

from pathlib import Path

from fastapi import APIRouter, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from pillowtest.api import errors
from pillowtest.api.config import cors_origins
from pillowtest.api.limits import BodyLimit
from pillowtest.api.routers import (
    analyze,
    calibration,
    demo,
    health,
    hearing,
    homes,
    level,
    measurements,
    privacy,
    reports,
    rooms,
)
from pillowtest.core.config import Settings
from pillowtest.storage.db import connect

ROUTERS = (health, calibration, analyze, homes, rooms, measurements, reports, hearing, demo,
           privacy, level)
WEB = Path(__file__).resolve().parent.parent / "web"


def create_app(settings: Settings | None = None) -> FastAPI:
    app = FastAPI(title="PillowTest", version="0.1.0",
                  description="Is a smoke alarm loud enough at the pillow?")
    app.state.settings = settings or Settings()
    # Migrate once at startup so concurrent first requests do not race.
    with connect(app.state.settings.db_path):
        pass
    api = APIRouter(prefix="/api/v1")
    for module in ROUTERS:
        api.include_router(module.router)
    app.include_router(api)
    # Mounted last so it never shadows an API route.
    app.mount("/", StaticFiles(directory=WEB, html=True), name="web")
    errors.install(app)
    app.add_middleware(BodyLimit)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=cors_origins(),
        allow_methods=["GET", "POST", "PUT", "DELETE"],
        allow_headers=["Content-Type", "X-PillowTest-Key"],
    )

    @app.middleware("http")
    async def secure_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Cache-Control"] = "no-store"
        return response

    return app
