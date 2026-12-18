from __future__ import annotations

import os
import re
import tempfile
from collections.abc import Iterator
from dataclasses import replace
from io import BytesIO
from pathlib import Path
from xml.etree import ElementTree

os.environ["APP_ENV"] = "test"
os.environ["SESSION_SECRET"] = "test-session-secret-with-more-than-thirty-two-characters"
_database_file = tempfile.NamedTemporaryFile(prefix="medic-school-test-", suffix=".db", delete=False)
_database_file.close()
os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{_database_file.name}"

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import delete

from backend.app.cli import create_admin
from backend.app.config import get_settings
from backend.app.database import SessionFactory
from backend.app import main as main_module
from backend.app.main import app
from backend.app.models import (
    Account,
    Article,
    ArticleComment,
    ForumComment,
    ForumTopic,
    Submission,
    Task,
)


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        portal = test_client.portal
        assert portal is not None
        portal.call(clear_database)
        portal.call(main_module.seed_initial_articles)
        yield test_client


async def clear_database() -> None:
    async with SessionFactory() as db:
        for model in (
            ArticleComment,
            Article,
            ForumComment,
            ForumTopic,
            Submission,
            Task,
            Account,
        ):
            await db.execute(delete(model))
        await db.commit()


def csrf(client: TestClient) -> dict[str, str]:
    return {"X-CSRF-Token": client.get("/api/auth/csrf").json()["csrf_token"]}


def register(client: TestClient, username: str = "learner") -> TestClient:
    response = client.post(
        "/api/auth/register",
        headers=csrf(client),
        json={
            "username": username,
            "password": "secure-test-password-2026",
            "full_name": "Тестовый пользователь",
        },
    )
    assert response.status_code == 201
    return client


async def add_task() -> None:
    async with SessionFactory() as db:
        db.add(
            Task(
                title="Тестовая задача",
                topic="Диагностика",
                description="Учебный пример.",
                options=["Первый", "Второй", "Третий"],
                correct_answer=1,
                explanation="Пояснение.",
                difficulty=10,
                solvability=50,
            )
        )
        await db.commit()


async def promote_account(username: str) -> None:
    from sqlalchemy import select

    async with SessionFactory() as db:
        account = await db.scalar(select(Account).where(Account.username == username))
        assert account is not None
        account.is_admin = True
        await db.commit()


def login_as_admin(client: TestClient, username: str = "root") -> None:
    client.post("/api/auth/logout", headers=csrf(client))
    response = client.post(
        "/api/auth/login",
        headers=csrf(client),
        json={"username": username, "password": "secure-test-password-2026"},
    )
    assert response.status_code == 200
    assert response.json()["is_admin"] is True


def test_registration_session_csrf_and_privilege_boundaries(client: TestClient) -> None:
    register(client)
    assert client.get("/api/auth/me").json()["username"] == "learner"
    forbidden = client.post(
        "/api/admin/tasks",
        headers=csrf(client),
        json={
            "title": "Blocked task",
            "topic": "Test",
            "description": "Should not be created.",
            "options": ["A", "B"],
            "correct_answer": 0,
        },
    )
    assert forbidden.status_code == 403
    invalid_csrf = client.post(
        "/api/forum/topics",
        headers={"X-CSRF-Token": "invalid"},
        json={"title": "No token", "body": "Should be rejected."},
    )
    assert invalid_csrf.status_code == 403


def test_cli_can_create_the_first_administrator(client: TestClient) -> None:
    portal = client.portal
    assert portal is not None
    portal.call(
        create_admin,
        "first-admin",
        "First Administrator",
        "secure-first-admin-password",
        "secure-first-admin-password",
    )
    login = client.post(
        "/api/auth/login",
        headers=csrf(client),
        json={"username": "first-admin", "password": "secure-first-admin-password"},
    )
    assert login.status_code == 200
    assert login.json()["is_admin"] is True
    assert client.get("/api/admin/users").status_code == 200


def test_bootstrap_environment_creates_or_resets_admin_password(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    portal = client.portal
    assert portal is not None
    bootstrap_settings = replace(
        main_module.settings,
        bootstrap_admin_password="secure-bootstrap-password",
        bootstrap_admin_username="bootstrap-admin",
        bootstrap_admin_full_name="Bootstrap Administrator",
    )
    monkeypatch.setattr(main_module, "settings", bootstrap_settings)
    portal.call(main_module.bootstrap_seed_accounts)

    login = client.post(
        "/api/auth/login",
        headers=csrf(client),
        json={"username": "bootstrap-admin", "password": "secure-bootstrap-password"},
    )
    assert login.status_code == 200
    assert login.json()["is_admin"] is True

    monkeypatch.setattr(
        main_module,
        "settings",
        replace(bootstrap_settings, bootstrap_admin_password="another-bootstrap-password"),
    )
    portal.call(main_module.bootstrap_seed_accounts)
    reset_login = client.post(
        "/api/auth/login",
        headers=csrf(client),
        json={"username": "bootstrap-admin", "password": "another-bootstrap-password"},
    )
    assert reset_login.status_code == 200

    monkeypatch.setattr(
        main_module,
        "settings",
        replace(bootstrap_settings, bootstrap_admin_password=None),
    )
    portal.call(main_module.bootstrap_seed_accounts)
    persisted_login = client.post(
        "/api/auth/login",
        headers=csrf(client),
        json={"username": "bootstrap-admin", "password": "another-bootstrap-password"},
    )
    assert persisted_login.status_code == 200


def test_docker_sqlite_database_uses_the_configured_persistent_path(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("MYSQL_HOST", raising=False)
    monkeypatch.setenv("SQLITE_DATABASE_PATH", "/data/medic-school.db")

    assert get_settings().database_url == "sqlite+aiosqlite:////data/medic-school.db"


def test_articles_are_seeded_and_support_authoring_and_comments(client: TestClient) -> None:
    seeded = client.get("/api/articles")
    assert seeded.status_code == 200
    assert len(seeded.json()) == 3
    assert all(article["comment_count"] == 0 for article in seeded.json())

    unauthorized = client.post(
        "/api/articles",
        headers=csrf(client),
        json={
            "title": "Unauthenticated article",
            "body": "This article should require a logged-in user to publish.",
        },
    )
    assert unauthorized.status_code == 401

    register(client)
    created = client.post(
        "/api/articles",
        headers=csrf(client),
        json={
            "title": "Мой учебный разбор",
            "body": "Это подробный учебный материал, написанный участником сообщества.",
        },
    )
    assert created.status_code == 201
    assert created.json()["author"]["username"] == "learner"

    article_id = seeded.json()[0]["id"]
    comment = client.post(
        f"/api/articles/{article_id}/comments",
        headers=csrf(client),
        json={"body": "Спасибо за полезный разбор!"},
    )
    assert comment.status_code == 201
    detail = client.get(f"/api/articles/{article_id}")
    assert detail.status_code == 200
    assert detail.json()["comment_count"] == 1
    assert detail.json()["comments"][0]["body"] == "Спасибо за полезный разбор!"


async def add_rank_data() -> None:
    async with SessionFactory() as db:
        accounts = [
            Account(
                username=f"student-{index:02}",
                password_hash="!disabled",
                full_name=f"Ученик {index:02}",
                bio="",
                is_active=True,
                is_admin=False,
            )
            for index in range(1, 13)
        ]
        admin = Account(
            username="ranking-admin",
            password_hash="!disabled",
            full_name="Администратор рейтинга",
            bio="",
            is_active=True,
            is_admin=True,
        )
        inactive = Account(
            username="inactive-student",
            password_hash="!disabled",
            full_name="Неактивный ученик",
            bio="",
            is_active=False,
            is_admin=False,
        )
        tasks = [
            Task(
                title=f"Рейтинговая задача {index}",
                topic="Тесты",
                description="Тестовая задача.",
                options=["Да", "Нет"],
                correct_answer=0,
                explanation="",
                difficulty=1,
                solvability=50,
            )
            for index in range(12)
        ]
        db.add_all([*accounts, admin, inactive, *tasks])
        await db.flush()
        db.add_all(
            Submission(
                account_id=account.id,
                task_id=task.id,
                selected_option=0,
                response_text="",
                is_correct=True,
            )
            for account, task in [
                (account, task)
                for count, account in enumerate(accounts, start=1)
                for task in tasks[:count]
            ]
        )
        db.add_all(
            Submission(
                account_id=account.id,
                task_id=task.id,
                selected_option=0,
                response_text="",
                is_correct=True,
            )
            for account in (admin, inactive)
            for task in tasks
        )
        await db.commit()


def test_rating_returns_ten_active_non_admin_students_by_solved_tasks(client: TestClient) -> None:
    portal = client.portal
    assert portal is not None
    portal.call(add_rank_data)

    response = client.get("/api/rating")
    assert response.status_code == 200
    ranking = response.json()
    assert len(ranking) == 10
    assert [entry["solved_count"] for entry in ranking] == list(range(12, 2, -1))
    assert [entry["rank"] for entry in ranking] == list(range(1, 11))
    assert "ranking-admin" not in {entry["username"] for entry in ranking}
    assert "inactive-student" not in {entry["username"] for entry in ranking}


def test_robots_and_sitemap_list_only_public_crawlable_routes(client: TestClient) -> None:
    deep_link = client.get("/info/articles/1")
    assert deep_link.status_code == 200
    assert deep_link.headers["content-type"].startswith("text/html")
    assert "<title>Как системно разбирать клинический случай — Medical School</title>" in deep_link.text
    assert 'content="https://efimenko-wp-2026-efimkka.msk1.amvera.tech/info/articles/1"' in deep_link.text
    private_task = client.get("/task/1")
    assert private_task.headers["x-robots-tag"] == "noindex, nofollow"
    assert '<meta name="robots" content="noindex, nofollow" />' in private_task.text
    assert client.get("/favicon.png").headers["content-type"] == "image/png"
    assert client.get("/og-image.png").headers["content-type"] == "image/png"

    topic = client.post(
        "/api/forum/topics",
        headers=csrf(client),
        json={"title": "Публичная тема", "body": "Проверка доступной поисковикам темы форума."},
    )
    assert topic.status_code == 401
    register(client)
    topic = client.post(
        "/api/forum/topics",
        headers=csrf(client),
        json={"title": "Публичная тема", "body": "Проверка доступной поисковикам темы форума."},
    )
    assert topic.status_code == 201
    article = client.post(
        "/api/articles",
        headers=csrf(client),
        json={
            "title": "Публичная статья",
            "body": "Материал для проверки попадания пользовательских статей в карту сайта.",
        },
    )
    assert article.status_code == 201

    article_id = client.get("/api/articles").json()[0]["id"]
    robots = client.get("/robots.txt")
    assert robots.status_code == 200
    assert "Sitemap: https://efimenko-wp-2026-efimkka.msk1.amvera.tech/sitemap.xml" in robots.text
    assert "Disallow: /api/" in robots.text

    sitemap = client.get("/sitemap.xml")
    assert sitemap.status_code == 200
    assert sitemap.headers["content-type"].startswith("application/xml")
    root = ElementTree.fromstring(sitemap.content)
    urls = {
        node.text
        for node in root.findall(".//{http://www.sitemaps.org/schemas/sitemap/0.9}loc")
        if node.text
    }
    assert "https://efimenko-wp-2026-efimkka.msk1.amvera.tech/info/articles" in urls
    assert f"https://efimenko-wp-2026-efimkka.msk1.amvera.tech/info/articles/{article_id}" in urls
    assert (
        f"https://efimenko-wp-2026-efimkka.msk1.amvera.tech/forum/{topic.json()['id']}"
        in urls
    )
    assert (
        f"https://efimenko-wp-2026-efimkka.msk1.amvera.tech/info/articles/{article.json()['id']}"
        in urls
    )
    assert not any("#" in url or "/task/" in url or "/admin" in url for url in urls)


def test_answer_submission_profile_statistics_and_pdf(client: TestClient) -> None:
    register(client)
    portal = client.portal
    assert portal is not None
    portal.call(add_task)
    public_task = client.get("/api/tasks/1").json()
    assert public_task["has_explanation"] is True
    assert public_task["explanation"] == ""
    unauthenticated = TestClient(app)
    try:
        rejected = unauthenticated.post(
            "/api/tasks/1/submissions",
            headers=csrf(unauthenticated),
            json={"selected_option": 1},
        )
        assert rejected.status_code == 401
    finally:
        unauthenticated.close()

    wrong = client.post(
        "/api/tasks/1/submissions",
        headers=csrf(client),
        json={"selected_option": 0, "response_text": "Пояснение"},
    )
    assert wrong.status_code == 200
    assert wrong.json()["is_correct"] is False
    assert wrong.json()["explanation"] == ""
    correct = client.post(
        "/api/tasks/1/submissions",
        headers=csrf(client),
        json={"selected_option": 1, "response_text": "Уточняю данные."},
    )
    assert correct.json()["is_correct"] is True
    assert correct.json()["explanation"] == "Пояснение."
    assert len(client.get("/api/profile/submissions").json()) == 1
    pdf = client.get("/api/profile/statistics.pdf")
    assert pdf.status_code == 200
    assert pdf.headers["content-type"] == "application/pdf"
    assert pdf.content.startswith(b"%PDF")


def test_avatar_is_validated_and_stored_as_database_blob(client: TestClient) -> None:
    register(client)
    image = BytesIO()
    Image.new("RGB", (4, 4), color=(60, 150, 120)).save(image, format="PNG")
    response = client.post(
        "/api/profile/avatar",
        headers=csrf(client),
        files={"file": ("profile.png", image.getvalue(), "image/png")},
    )
    assert response.status_code == 200
    assert response.json()["avatar_url"].startswith("/api/users/")
    stored_image = client.get(response.json()["avatar_url"])
    assert stored_image.status_code == 200
    assert stored_image.headers["content-type"] == "image/png"
    assert stored_image.content.startswith(b"\x89PNG")

    invalid = client.post(
        "/api/profile/avatar",
        headers=csrf(client),
        files={"file": ("not-image.png", b"not an image", "image/png")},
    )
    assert invalid.status_code == 400


def test_admin_task_and_forum_moderation(client: TestClient) -> None:
    register(client)
    portal = client.portal
    assert portal is not None
    portal.call(promote_account, "learner")
    task = client.post(
        "/api/admin/tasks",
        headers=csrf(client),
        json={
            "title": "Новая задача",
            "topic": "Диагностика",
            "description": "Новое условие",
            "options": ["A", "B", "C"],
            "correct_answer": 2,
            "explanation": "Разбор",
        },
    )
    assert task.status_code == 201
    task_id = task.json()["id"]
    assert task.json()["correct_answer"] == 2
    task_update = client.put(
        f"/api/admin/tasks/{task_id}",
        headers=csrf(client),
        json={
            "title": "Обновлённая задача",
            "topic": "Профилактика",
            "description": "Обновлённое условие",
            "options": ["Да", "Нет"],
            "correct_answer": 1,
        },
    )
    assert task_update.status_code == 200
    assert task_update.json()["title"] == "Обновлённая задача"

    topic = client.post(
        "/api/forum/topics",
        headers=csrf(client),
        json={"title": "Новая тема", "body": "Текст обсуждения"},
    )
    assert topic.status_code == 201
    topic_id = topic.json()["id"]
    comment = client.post(
        f"/api/forum/topics/{topic_id}/comments",
        headers=csrf(client),
        json={"body": "Комментарий"},
    )
    assert comment.status_code == 201
    moderated = client.delete(
        f"/api/admin/comments/{comment.json()['id']}",
        headers=csrf(client),
    )
    assert moderated.status_code == 204
    assert client.get(f"/api/forum/topics/{topic_id}").json()["comments"] == []
    deleted_topic = client.delete(
        f"/api/admin/topics/{topic_id}",
        headers=csrf(client),
    )
    assert deleted_topic.status_code == 204
    assert client.get(f"/api/forum/topics/{topic_id}").status_code == 404


def test_admin_can_register_and_delete_another_administrator(client: TestClient) -> None:
    register(client, "root")
    portal = client.portal
    assert portal is not None
    portal.call(promote_account, "root")
    own_id = client.get("/api/auth/me").json()["id"]
    self_delete = client.delete(f"/api/admin/users/{own_id}", headers=csrf(client))
    assert self_delete.status_code == 400
    new_admin = client.post(
        "/api/admin/admins",
        headers=csrf(client),
        json={
            "username": "second-admin",
            "password": "secure-second-admin-password",
            "full_name": "Второй администратор",
        },
    )
    assert new_admin.status_code == 201
    assert new_admin.json()["is_admin"] is True
    deleted = client.delete(
        f"/api/admin/users/{new_admin.json()['id']}",
        headers=csrf(client),
    )
    assert deleted.status_code == 204


def test_mysql_dump_contains_the_requested_demo_dataset() -> None:
    dump_path = Path(__file__).resolve().parents[2] / "database" / "medic-school.sql"
    dump = dump_path.read_text(encoding="utf-8")

    def insert_rows(table: str) -> list[str]:
        statement = re.search(
            rf"INSERT INTO {table}\b.*?;\s",
            dump,
            flags=re.DOTALL,
        )
        assert statement is not None
        return re.findall(r"^\s*\(\d+,", statement.group(0), flags=re.MULTILINE)

    accounts_statement = re.search(r"INSERT INTO accounts .*?;\s", dump, flags=re.DOTALL)
    assert accounts_statement is not None
    assert len(insert_rows("accounts")) == 6
    assert len(insert_rows("tasks")) == 10
    assert len(insert_rows("forum_topics")) == 3
    assert len(insert_rows("forum_comments")) == 6
    assert re.search(r"^\s*\(\d+,\s*'admin',", accounts_statement.group(0), re.MULTILINE)

    submissions_statement = re.search(r"INSERT INTO submissions .*?;\s", dump, flags=re.DOTALL)
    assert submissions_statement is not None
    solved_counts = {
        int(account_id): len(re.findall(rf"^\s*\(\d+,\s*{account_id},", submissions_statement.group(0), re.MULTILINE))
        for account_id in range(2, 7)
    }
    assert sorted(solved_counts.values()) == [1, 3, 5, 7, 10]

    comments_statement = re.search(
        r"INSERT INTO forum_comments\b.*?;\s",
        dump,
        flags=re.DOTALL,
    )
    assert comments_statement is not None
    comments_by_topic = {
        int(topic_id): len(
            re.findall(
                rf"^\s*\(\d+,\s*{topic_id},",
                comments_statement.group(0),
                flags=re.MULTILINE,
            )
        )
        for topic_id in range(1, 4)
    }
    assert sorted(comments_by_topic.values()) == [1, 2, 3]


def teardown_module() -> None:
    Path(_database_file.name).unlink(missing_ok=True)
