from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import datetime, timezone
from html import escape
from pathlib import Path
import re

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, PlainTextResponse, Response
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from starlette.middleware.sessions import SessionMiddleware

from .api import router
from .config import get_settings, validate_production_settings
from .database import SessionFactory, close_database, create_tables
from .models import Account, Article, ForumTopic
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

PUBLIC_SITEMAP_PATHS = (
    "/",
    "/info/rules",
    "/archive",
    "/info/rating",
    "/forum",
    "/info/articles",
)

ROUTE_SEO = {
    "/": {
        "title": "Medical School — интерактивная медицинская школа",
        "description": "Учебная платформа для молодых врачей: клинические задачи, статьи и профессиональное сообщество.",
    },
    "/info/rules": {
        "title": "Правила сообщества — Medical School",
        "description": "Правила общения, публикации медицинских материалов и защиты конфиденциальности в Medical School.",
    },
    "/archive": {
        "title": "Архив клинических задач — Medical School",
        "description": "Тренируйтесь на интерактивных учебных задачах и выбирайте темы для самостоятельной практики.",
    },
    "/info/rating": {
        "title": "Рейтинг учеников — Medical School",
        "description": "Десять активных участников Medical School с наибольшим количеством решённых учебных задач.",
    },
    "/forum": {
        "title": "Форум медицинского сообщества — Medical School",
        "description": "Обсуждения учебных задач, вопросы и обмен опытом участников Medical School.",
    },
    "/info/articles": {
        "title": "Медицинские статьи — Medical School",
        "description": "Учебные статьи по клиническому мышлению и решению задач от редакции и участников Medical School.",
    },
    "/system": {
        "title": "Состояние системы — Medical School",
        "description": "Статус работы учебной платформы Medical School.",
        "robots": "noindex, nofollow",
    },
    "/admin": {
        "title": "Панель администратора — Medical School",
        "description": "Управление учебной платформой Medical School.",
        "robots": "noindex, nofollow",
    },
}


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


async def page_seo(path: str) -> dict[str, str]:
    if path in ROUTE_SEO:
        return ROUTE_SEO[path]
    if re.fullmatch(r"/task/[^/]+", path):
        return {
            "title": "Клиническая задача — Medical School",
            "description": "Интерактивная учебная задача Medical School.",
            "robots": "noindex, nofollow",
        }
    if re.fullmatch(r"/forum/[^/]+/answer", path):
        return {
            "title": "Ответ в форуме — Medical School",
            "description": "Напишите ответ в обсуждении Medical School.",
            "robots": "noindex, nofollow",
        }

    article_match = re.fullmatch(r"/info/articles/(\d+)", path)
    topic_match = re.fullmatch(r"/forum/(\d+)", path)
    if article_match or topic_match:
        article_id = int(article_match.group(1)) if article_match is not None else None
        topic_id = int(topic_match.group(1)) if topic_match is not None else None
        async with SessionFactory() as db:
            if article_id is not None:
                article = await db.get(Article, article_id)
                if article is not None:
                    body = re.sub(r"\s+", " ", article.body).strip()
                    description = f"{body[:157].rstrip()}…" if len(body) > 160 else body
                    return {
                        "title": f"{article.title} — Medical School",
                        "description": description,
                        "type": "article",
                    }
            elif topic_id is not None:
                topic = await db.get(ForumTopic, topic_id)
                if topic is not None:
                    body = re.sub(r"\s+", " ", topic.body).strip()
                    description = f"{body[:157].rstrip()}…" if len(body) > 160 else body
                    return {
                        "title": f"{topic.title} — форум Medical School",
                        "description": description,
                    }
        return {
            "title": "Страница не найдена — Medical School",
            "description": "Запрошенная публикация не найдена.",
            "robots": "noindex, nofollow",
        }

    return {
        "title": "Medical School — учебная платформа",
        "description": "Учебная платформа Medical School для молодых врачей: клинические задачи, статьи и сообщество.",
        "robots": "noindex, nofollow",
    }


def render_page_metadata(document: str, path: str, metadata: dict[str, str]) -> str:
    title = escape(metadata["title"])
    description = escape(metadata["description"], quote=True)
    canonical = escape(f"{settings.public_site_url}{path}", quote=True)
    image = escape(f"{settings.public_site_url}/og-image.png", quote=True)
    robots = escape(metadata.get("robots", "index, follow"), quote=True)
    open_graph_type = escape(metadata.get("type", "website"), quote=True)
    replacements = (
        (r"<title>.*?</title>", f"<title>{title}</title>"),
        (
            r'<meta\s+name="description"[^>]*>',
            f'<meta name="description" content="{description}" />',
        ),
        (r'<meta\s+name="robots"[^>]*>', f'<meta name="robots" content="{robots}" />'),
        (r'<meta\s+property="og:type"[^>]*>', f'<meta property="og:type" content="{open_graph_type}" />'),
        (r'<meta\s+property="og:title"[^>]*>', f'<meta property="og:title" content="{title}" />'),
        (
            r'<meta\s+property="og:description"[^>]*>',
            f'<meta property="og:description" content="{description}" />',
        ),
        (r'<meta\s+property="og:url"[^>]*>', f'<meta property="og:url" content="{canonical}" />'),
        (r'<meta\s+property="og:image"[^>]*>', f'<meta property="og:image" content="{image}" />'),
        (r'<meta\s+name="twitter:title"[^>]*>', f'<meta name="twitter:title" content="{title}" />'),
        (
            r'<meta\s+name="twitter:description"[^>]*>',
            f'<meta name="twitter:description" content="{description}" />',
        ),
        (r'<meta\s+name="twitter:image"[^>]*>', f'<meta name="twitter:image" content="{image}" />'),
        (
            r'<link\s+rel="canonical"[^>]*>',
            f'<link rel="canonical" href="{canonical}" />',
        ),
    )
    for pattern, replacement in replacements:
        document = re.sub(pattern, lambda _: replacement, document, count=1, flags=re.DOTALL)
    return document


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

    @application.get("/favicon.png", include_in_schema=False)
    async def favicon() -> FileResponse:
        return FileResponse(frontend_dist / "favicon.png", media_type="image/png")

    @application.get("/og-image.png", include_in_schema=False)
    async def social_preview_image() -> FileResponse:
        return FileResponse(frontend_dist / "og-image.png", media_type="image/png")

    @application.get("/robots.txt", include_in_schema=False)
    async def robots_txt() -> PlainTextResponse:
        content = "\n".join(
            (
                "User-agent: *",
                "Allow: /",
                "Disallow: /api/",
                "",
                f"Sitemap: {settings.public_site_url}/sitemap.xml",
                "",
            )
        )
        return PlainTextResponse(content, headers={"Cache-Control": "public, max-age=3600"})

    @application.get("/sitemap.xml", include_in_schema=False)
    async def sitemap_xml() -> Response:
        urls = [
            f"<url><loc>{escape(settings.public_site_url + path)}</loc></url>"
            for path in PUBLIC_SITEMAP_PATHS
        ]
        async with SessionFactory() as db:
            articles = (
                await db.execute(
                    select(Article.id, Article.created_at)
                    .order_by(Article.created_at.desc(), Article.id.desc())
                    .limit(50_000)
                )
            ).all()
            remaining_urls = 50_000 - len(articles)
            topics = (
                await db.execute(
                    select(ForumTopic.id, ForumTopic.created_at)
                    .order_by(ForumTopic.created_at.desc(), ForumTopic.id.desc())
                    .limit(remaining_urls)
                )
            ).all()

        def append_entry(path: str, modified: datetime | None) -> None:
            lastmod = ""
            if modified is not None:
                if modified.tzinfo is None:
                    modified = modified.replace(tzinfo=timezone.utc)
                lastmod = f"<lastmod>{modified.date().isoformat()}</lastmod>"
            urls.append(
                f"<url><loc>{escape(settings.public_site_url + path)}</loc>{lastmod}</url>"
            )

        for article_id, created_at in articles:
            append_entry(f"/info/articles/{article_id}", created_at)
        for topic_id, created_at in topics:
            append_entry(f"/forum/{topic_id}", created_at)

        sitemap = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
            + "".join(urls)
            + "</urlset>"
        )
        return Response(
            content=sitemap,
            media_type="application/xml",
            headers={"Cache-Control": "public, max-age=300"},
        )

    @application.exception_handler(404)
    async def not_found(request: Request, exc: Exception) -> JSONResponse | HTMLResponse:
        del exc
        if request.url.path.startswith("/api/"):
            return JSONResponse(status_code=404, content={"detail": "Not found."})
        index_file = frontend_dist / "index.html"
        if index_file.is_file():
            document = index_file.read_text(encoding="utf-8")
            metadata = await page_seo(request.url.path)
            document = render_page_metadata(document, request.url.path, metadata)
            robots = metadata.get("robots", "index, follow")
            return HTMLResponse(
                content=document,
                headers={"X-Robots-Tag": robots},
            )
        return JSONResponse(status_code=404, content={"detail": "Frontend build not found."})

    return application


app = create_app()
