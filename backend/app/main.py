from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
import re

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from starlette.middleware.sessions import SessionMiddleware

from .api import router
from .config import get_settings, validate_production_settings
from .database import SessionFactory, close_database, create_tables
from .models import Account, Article
from .security import hash_password

settings = get_settings()

INITIAL_ARTICLES = (
    (
        "Как системно разбирать клинический случай",
        "Учебный разбор начинается с ясного вопроса: что именно требуется объяснить или решить? "
        "Сначала отделите наблюдаемые факты от предположений, затем отметьте, каких данных не хватает. "
        "Это помогает не подменять анализ первой пришедшей в голову версией.\n\n"
        "Сформулируйте несколько возможных объяснений и для каждого укажите, какие факты его поддерживают, "
        "а какие — нет. После этого определите, какое дополнительное наблюдение или исследование лучше "
        "всего различит версии. В учебной задаче полезно также назвать ограничения исходных данных.\n\n"
        "В конце кратко изложите ход рассуждений и проверьте, отвечает ли вывод на вопрос задачи. "
        "Этот материал предназначен для обучения и не заменяет клинические рекомендации или решение "
        "лечащей медицинской команды.",
    ),
    (
        "Дифференциальное мышление без преждевременных выводов",
        "Типичная ошибка при решении клинической задачи — слишком рано остановиться на первом правдоподобном "
        "объяснении. Чтобы снизить этот риск, перед выбором ответа перечислите несколько альтернатив и "
        "попробуйте найти данные, которые могли бы им противоречить.\n\n"
        "Полезно различать вероятность версии и цену ошибки: в реальной практике решения зависят не только "
        "от того, что кажется наиболее вероятным, но и от контекста, рисков и применимых рекомендаций. "
        "В учебном разборе отмечайте неопределённость прямо, а не скрывайте её за уверенной формулировкой.\n\n"
        "Обсуждайте ход мысли с коллегами и проверяйте факты по актуальным профессиональным источникам. "
        "Статья носит образовательный характер и не является индивидуальной медицинской рекомендацией.",
    ),
    (
        "Как извлекать пользу из разбора задачи",
        "После ответа уделите время не только правильному варианту, но и объяснению, почему остальные варианты "
        "не подходят. Запишите ключевой факт, который повлиял на выбор, и вопрос, который остался открытым.\n\n"
        "Если ответ оказался неверным, восстановите цепочку рассуждений: какие данные вы заметили, что "
        "предположили и на каком шаге вывод перестал следовать из фактов? Такой разбор помогает обнаружить "
        "повторяющийся пробел в знаниях и выбрать конкретную тему для повторения.\n\n"
        "Возвращайтесь к заметкам через некоторое время и попробуйте объяснить вывод своими словами. "
        "Регулярная практика полезна, но учебные задачи не заменяют обучение под наблюдением специалистов "
        "и действующие клинические рекомендации.",
    ),
)


async def bootstrap_seed_accounts() -> None:
    if not settings.bootstrap_admin_password and not settings.demo_user_password:
        return
    admin_password = settings.bootstrap_admin_password
    if admin_password:
        if len(admin_password) < 12:
            raise RuntimeError("BOOTSTRAP_ADMIN_PASSWORD must contain at least 12 characters.")
        admin_username = settings.bootstrap_admin_username.strip().lower()
        if not re.fullmatch(r"[a-zA-Z0-9_.-]{3,32}", admin_username):
            raise RuntimeError("BOOTSTRAP_ADMIN_USERNAME must contain 3–32 valid username characters.")
        admin_full_name = settings.bootstrap_admin_full_name.strip()
        if not admin_full_name or len(admin_full_name) > 120:
            raise RuntimeError("BOOTSTRAP_ADMIN_FULL_NAME must contain 1–120 characters.")

    async with SessionFactory() as db:
        if admin_password:
            admin = await db.scalar(
                select(Account).where(Account.username == admin_username)
            )
            if admin is None:
                admin = Account(
                    username=admin_username,
                    password_hash=hash_password(admin_password),
                    full_name=admin_full_name,
                    is_admin=True,
                    is_active=True,
                )
                db.add(admin)
                try:
                    await db.flush()
                except IntegrityError as exc:
                    await db.rollback()
                    admin = await db.scalar(
                        select(Account).where(Account.username == admin_username)
                    )
                    if admin is None:
                        raise RuntimeError("Could not create the bootstrap administrator account.") from exc
            if not admin.is_admin:
                raise RuntimeError(
                    "BOOTSTRAP_ADMIN_USERNAME belongs to a non-administrator account."
                )
            admin.password_hash = hash_password(admin_password)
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


async def seed_initial_articles() -> None:
    async with SessionFactory() as db:
        if await db.scalar(select(Article.id).limit(1)) is not None:
            return
        db.add_all(Article(title=title, body=body) for title, body in INITIAL_ARTICLES)
        await db.commit()


@asynccontextmanager
async def lifespan(_: FastAPI):
    validate_production_settings(settings)
    await create_tables()
    await bootstrap_seed_accounts()
    await seed_initial_articles()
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
