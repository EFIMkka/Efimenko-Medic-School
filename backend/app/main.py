from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select
from starlette.middleware.sessions import SessionMiddleware

from .api import router
from .config import get_settings, validate_production_settings
from .database import SessionFactory, close_database, create_tables
from .models import Account
from .security import hash_password

settings = get_settings()


async def bootstrap_seed_accounts() -> None:
    if not settings.bootstrap_admin_password and not settings.demo_user_password:
        return
    async with SessionFactory() as db:
        admin = await db.get(Account, 1)
        if admin and admin.is_admin and admin.password_hash.startswith("!"):
            if settings.bootstrap_admin_password:
                if len(settings.bootstrap_admin_password) < 12:
                    raise RuntimeError("BOOTSTRAP_ADMIN_PASSWORD must contain at least 12 characters.")
                admin.password_hash = hash_password(settings.bootstrap_admin_password)
        if settings.demo_user_password:
            if len(settings.demo_user_password) < 12:
                raise RuntimeError("DEMO_USER_PASSWORD must contain at least 12 characters.")
            users = (
                await db.scalars(
                    select(Account).where(
                        Account.is_admin.is_(False),
                        Account.password_hash.startswith("!"),
                    )
                )
            ).all()
            for user in users:
                user.password_hash = hash_password(settings.demo_user_password)
        await db.commit()


@asynccontextmanager
async def lifespan(_: FastAPI):
    validate_production_settings(settings)
    await create_tables()
    await bootstrap_seed_accounts()
    try:
        yield
    finally:
        await close_database()


def create_app() -> FastAPI:
    application = FastAPI(
        title="Medical School API",
        description="API for the Medical School learning platform.",
        version="1.0.0",
        docs_url="/api/docs",
        redoc_url=None,
        lifespan=lifespan,
    )
    application.add_middleware(
        SessionMiddleware,
        secret_key=settings.session_secret,
        session_cookie="medic_school_session",
        max_age=60 * 60 * 24 * 14,
        same_site="lax",
        https_only=settings.session_https_only,
    )
    application.include_router(router)

    frontend_dist = Path(__file__).resolve().parents[2] / "dist"
    assets_dir = frontend_dist / "assets"
    if assets_dir.is_dir():
        application.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    @application.exception_handler(404)
    async def not_found(request: Request, exc: Exception) -> JSONResponse | FileResponse:
        if request.url.path.startswith("/api/"):
            return JSONResponse(status_code=404, content={"detail": "Not found."})
        index_file = frontend_dist / "index.html"
        if index_file.is_file():
            return FileResponse(index_file)
        return JSONResponse(status_code=404, content={"detail": "Frontend build not found."})

    return application


app = create_app()
