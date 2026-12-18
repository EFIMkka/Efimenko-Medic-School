from __future__ import annotations

import os
from dataclasses import dataclass

from sqlalchemy.engine import URL


@dataclass(frozen=True)
class Settings:
    environment: str
    session_secret: str
    session_https_only: bool
    database_url: str
    bootstrap_admin_password: str | None
    bootstrap_admin_username: str
    bootstrap_admin_full_name: str
    demo_user_password: str | None
    public_site_url: str
    max_avatar_bytes: int = 2 * 1024 * 1024


def get_settings() -> Settings:
    environment = os.getenv("APP_ENV", "development")
    session_secret = os.getenv("SESSION_SECRET", "local-development-secret-change-before-deploy")
    database_url = os.getenv("DATABASE_URL")

    if not database_url:
        mysql_host = os.getenv("MYSQL_HOST")
        if mysql_host:
            database_url = str(
                URL.create(
                    "mysql+aiomysql",
                    username=os.getenv("MYSQL_USER", "medic_school"),
                    password=os.getenv("MYSQL_PASSWORD", ""),
                    host=mysql_host,
                    port=int(os.getenv("MYSQL_PORT", "3306")),
                    database=os.getenv("MYSQL_DATABASE", "medic_school"),
                    query={"charset": "utf8mb4"},
                )
            )
        else:
            sqlite_path = os.getenv("SQLITE_DATABASE_PATH", "./medic_school.db")
            database_url = f"sqlite+aiosqlite:///{sqlite_path}"

    return Settings(
        environment=environment,
        session_secret=session_secret,
        session_https_only=environment == "production",
        database_url=database_url,
        bootstrap_admin_password=os.getenv("BOOTSTRAP_ADMIN_PASSWORD") or None,
        bootstrap_admin_username=os.getenv("BOOTSTRAP_ADMIN_USERNAME", "admin"),
        bootstrap_admin_full_name=os.getenv(
            "BOOTSTRAP_ADMIN_FULL_NAME",
            "Администратор Medical School",
        ),
        demo_user_password=os.getenv("DEMO_USER_PASSWORD") or None,
        public_site_url=os.getenv(
            "PUBLIC_SITE_URL",
            "https://efimenko-wp-2026-efimkka.msk1.amvera.tech",
        ).rstrip("/"),
    )


def validate_production_settings(settings: Settings) -> None:
    if settings.environment != "production":
        return
    if settings.session_secret.startswith("local-only-change-"):
        raise RuntimeError("SESSION_SECRET must be set to a unique secret in production.")
    if len(settings.session_secret) < 32:
        raise RuntimeError("SESSION_SECRET must contain at least 32 characters.")
