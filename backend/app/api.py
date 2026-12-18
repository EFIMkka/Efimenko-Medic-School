from __future__ import annotations

from datetime import UTC, datetime
from io import BytesIO
from pathlib import Path
from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    Request,
    Response,
    UploadFile,
    status,
)
from PIL import Image, UnidentifiedImageError
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from .config import get_settings
from .database import get_db
from .dependencies import administrator, current_account, optional_account, require_csrf
from .models import (
    Account,
    Article,
    ArticleComment,
    ForumComment,
    ForumTopic,
    Submission,
    Task,
    account_to_dict,
)
from .schemas import (
    AdminRegistrationInput,
    ArticleCommentInput,
    ArticleCommentOut,
    ArticleDetailOut,
    ArticleInput,
    ArticleOut,
    ForumCommentInput,
    ForumCommentOut,
    ForumTopicDetailOut,
    ForumTopicInput,
    ForumTopicOut,
    LoginInput,
    RatingEntryOut,
    RegistrationInput,
    SubmissionOut,
    TaskAdminOut,
    TaskAnswerInput,
    TaskInput,
    TaskOut,
    UserOut,
    UserProfileUpdate,
)
from .security import hash_password, new_csrf_token, verify_password

router = APIRouter(prefix="/api")
settings = get_settings()


def public_task(task: Task, *, accepted: int, solved: bool) -> TaskOut:
    return TaskOut(
        id=task.id,
        title=task.title,
        topic=task.topic,
        description=task.description,
        options=task.options,
        explanation=task.explanation if solved else "",
        has_explanation=bool(task.explanation),
        difficulty=task.difficulty,
        solvability=task.solvability,
        accepted=accepted,
        solved=solved,
    )


async def accepted_count(db: AsyncSession, task_id: int) -> int:
    return int(
        await db.scalar(
            select(func.count(Submission.id)).where(
                Submission.task_id == task_id,
                Submission.is_correct.is_(True),
            )
        )
        or 0
    )


async def task_solved_by_user(db: AsyncSession, task_id: int, account_id: int | None) -> bool:
    if account_id is None:
        return False
    return (
        await db.scalar(
            select(Submission.id).where(
                Submission.task_id == task_id,
                Submission.account_id == account_id,
                Submission.is_correct.is_(True),
            )
        )
    ) is not None


def user_out(account: Account) -> UserOut:
    return UserOut(**account_to_dict(account))


async def topic_out(db: AsyncSession, topic: ForumTopic) -> ForumTopicOut:
    count = int(
        await db.scalar(
            select(func.count(ForumComment.id)).where(ForumComment.topic_id == topic.id)
        )
        or 0
    )
    return ForumTopicOut(
        id=topic.id,
        title=topic.title,
        body=topic.body,
        created_at=topic.created_at,
        author=user_out(topic.author),
        comment_count=count,
    )


async def article_out(db: AsyncSession, article: Article) -> ArticleOut:
    count = int(
        await db.scalar(
            select(func.count(ArticleComment.id)).where(ArticleComment.article_id == article.id)
        )
        or 0
    )
    return ArticleOut(
        id=article.id,
        title=article.title,
        body=article.body,
        created_at=article.created_at,
        author=user_out(article.author) if article.author else None,
        comment_count=count,
    )


@router.get("/health")
async def health(db: AsyncSession = Depends(get_db)) -> dict[str, str]:
    await db.scalar(select(1))
    return {"status": "ok"}


@router.get("/auth/csrf")
async def csrf_token(request: Request) -> dict[str, str]:
    token = request.session.get("csrf_token")
    if not isinstance(token, str):
        token = new_csrf_token()
        request.session["csrf_token"] = token
    return {"csrf_token": token}


@router.get("/auth/me", response_model=UserOut | None)
async def me(account: Account | None = Depends(optional_account)) -> UserOut | None:
    return user_out(account) if account else None


@router.post("/auth/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
async def register(
    payload: RegistrationInput,
    request: Request,
    _: Annotated[None, Depends(require_csrf)],
    db: AsyncSession = Depends(get_db),
) -> UserOut:
    account = Account(
        username=payload.username.lower(),
        password_hash=hash_password(payload.password),
        full_name=payload.full_name.strip(),
    )
    db.add(account)
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(status_code=409, detail="This username is already registered.") from exc
    await db.refresh(account)
    request.session.clear()
    request.session["account_id"] = account.id
    request.session["csrf_token"] = new_csrf_token()
    return user_out(account)


@router.post("/auth/login", response_model=UserOut)
async def login(
    payload: LoginInput,
    request: Request,
    _: Annotated[None, Depends(require_csrf)],
    db: AsyncSession = Depends(get_db),
) -> UserOut:
    account = await db.scalar(
        select(Account).where(Account.username == payload.username.lower(), Account.is_active.is_(True))
    )
    verified = verify_password(
        payload.password,
        account.password_hash if account is not None else "!unusable-account-password",
    )
    if account is None or not verified:
        raise HTTPException(status_code=401, detail="Incorrect username or password.")
    request.session.clear()
    request.session["account_id"] = account.id
    request.session["csrf_token"] = new_csrf_token()
    return user_out(account)


@router.post("/auth/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    request: Request,
    _: Annotated[None, Depends(require_csrf)],
    account: Account = Depends(current_account),
) -> Response:
    del account
    request.session.clear()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/profile", response_model=UserOut)
async def get_profile(account: Account = Depends(current_account)) -> UserOut:
    return user_out(account)


@router.patch("/profile", response_model=UserOut)
async def update_profile(
    payload: UserProfileUpdate,
    _: Annotated[None, Depends(require_csrf)],
    account: Account = Depends(current_account),
    db: AsyncSession = Depends(get_db),
) -> UserOut:
    changes = payload.model_dump(exclude_unset=True)
    if "full_name" in changes and changes["full_name"] is not None:
        account.full_name = changes["full_name"].strip()
    if "bio" in changes and changes["bio"] is not None:
        account.bio = changes["bio"].strip()
    await db.commit()
    await db.refresh(account)
    return user_out(account)


@router.post("/profile/avatar", response_model=UserOut)
async def update_avatar(
    _: Annotated[None, Depends(require_csrf)],
    file: Annotated[UploadFile, File()],
    account: Account = Depends(current_account),
    db: AsyncSession = Depends(get_db),
) -> UserOut:
    if file.size is not None and file.size > settings.max_avatar_bytes:
        raise HTTPException(status_code=413, detail="The image must be no larger than 2 MB.")
    raw_image = await file.read(settings.max_avatar_bytes + 1)
    await file.close()
    if len(raw_image) > settings.max_avatar_bytes:
        raise HTTPException(status_code=413, detail="The image must be no larger than 2 MB.")
    try:
        with Image.open(BytesIO(raw_image)) as image:
            if image.width > 6000 or image.height > 6000:
                raise HTTPException(status_code=400, detail="Image dimensions must not exceed 6000×6000.")
            image.load()
            normalized = BytesIO()
            if image.format == "PNG":
                image.save(normalized, format="PNG", optimize=True)
                content_type = "image/png"
            else:
                image.convert("RGB").save(normalized, format="JPEG", quality=88, optimize=True)
                content_type = "image/jpeg"
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise HTTPException(status_code=400, detail="Upload a valid PNG, JPEG, or GIF image.") from exc
    avatar_blob = normalized.getvalue()
    if len(avatar_blob) > settings.max_avatar_bytes:
        raise HTTPException(status_code=413, detail="The processed image must be no larger than 2 MB.")
    account.avatar_blob = avatar_blob
    account.avatar_content_type = content_type
    await db.commit()
    await db.refresh(account)
    return user_out(account)


@router.delete("/profile/avatar", response_model=UserOut)
async def delete_avatar(
    _: Annotated[None, Depends(require_csrf)],
    account: Account = Depends(current_account),
    db: AsyncSession = Depends(get_db),
) -> UserOut:
    account.avatar_blob = None
    account.avatar_content_type = None
    await db.commit()
    await db.refresh(account)
    return user_out(account)


@router.get("/users/{account_id}/avatar")
async def get_avatar(account_id: int, db: AsyncSession = Depends(get_db)) -> Response:
    account = await db.get(Account, account_id)
    if account is None or account.avatar_blob is None or account.avatar_content_type is None:
        raise HTTPException(status_code=404, detail="Profile image not found.")
    return Response(
        content=account.avatar_blob,
        media_type=account.avatar_content_type,
        headers={"Cache-Control": "public, no-cache"},
    )


@router.get("/profile/submissions", response_model=list[SubmissionOut])
async def profile_submissions(
    account: Account = Depends(current_account),
    db: AsyncSession = Depends(get_db),
) -> list[SubmissionOut]:
    rows = (
        await db.execute(
            select(Submission, Task.title)
            .join(Task, Task.id == Submission.task_id)
            .where(Submission.account_id == account.id)
            .order_by(Submission.submitted_at.desc(), Submission.id.desc())
        )
    ).all()
    return [
        SubmissionOut(
            id=submission.id,
            task_id=submission.task_id,
            task_title=title,
            selected_option=submission.selected_option,
            is_correct=submission.is_correct,
            submitted_at=submission.submitted_at,
        )
        for submission, title in rows
    ]


def _register_pdf_font() -> str:
    if "MedicSchool" in pdfmetrics.getRegisteredFontNames():
        return "MedicSchool"
    candidates = (
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
        Path("C:/Windows/Fonts/arial.ttf"),
    )
    for candidate in candidates:
        if candidate.is_file():
            pdfmetrics.registerFont(TTFont("MedicSchool", str(candidate)))
            return "MedicSchool"
    return "Helvetica"


@router.get("/profile/statistics.pdf")
async def download_statistics(
    account: Account = Depends(current_account),
    db: AsyncSession = Depends(get_db),
) -> Response:
    rows = (
        await db.execute(
            select(Submission, Task.title)
            .join(Task, Task.id == Submission.task_id)
            .where(Submission.account_id == account.id)
            .order_by(Submission.submitted_at.desc(), Submission.id.desc())
        )
    ).all()
    total = len(rows)
    solved = sum(1 for submission, _ in rows if submission.is_correct)
    buffer = BytesIO()
    pdf = Canvas(buffer, pagesize=A4)
    font = _register_pdf_font()
    pdf.setTitle("Medical School — статистика прохождения")
    pdf.setFont(font, 17)
    pdf.drawString(48, 790, "Medical School")
    pdf.setFont(font, 12)
    pdf.drawString(48, 764, f"Статистика пользователя: {account.full_name}")
    pdf.drawString(48, 744, f"Логин: {account.username}")
    pdf.drawString(48, 724, f"Выполнено задач: {solved} из {total}")
    y = 688
    pdf.setFont(font, 10)
    for submission, title in rows:
        line = f"{submission.submitted_at:%d.%m.%Y %H:%M}  |  {title}  |  {'Решена' if submission.is_correct else 'Неверный ответ'}"
        if y < 52:
            pdf.showPage()
            pdf.setFont(font, 10)
            y = 790
        pdf.drawString(48, y, line[:120])
        y -= 18
    pdf.setFont(font, 9)
    pdf.drawString(48, 34, f"Создано: {datetime.now(UTC):%d.%m.%Y %H:%M} UTC")
    pdf.save()
    return Response(
        content=buffer.getvalue(),
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="medic-school-statistics.pdf"'},
    )


@router.get("/rating", response_model=list[RatingEntryOut])
async def get_rating(db: AsyncSession = Depends(get_db)) -> list[RatingEntryOut]:
    solved_count = func.count(Submission.task_id)
    rows = (
        await db.execute(
            select(Account.full_name, Account.username, solved_count.label("solved_count"))
            .join(Submission, Submission.account_id == Account.id)
            .where(
                Account.is_active.is_(True),
                Account.is_admin.is_(False),
                Submission.is_correct.is_(True),
            )
            .group_by(Account.id, Account.full_name, Account.username)
            .order_by(solved_count.desc(), Account.full_name, Account.id)
            .limit(10)
        )
    ).all()
    return [
        RatingEntryOut(
            rank=rank,
            full_name=full_name,
            username=username,
            solved_count=count,
        )
        for rank, (full_name, username, count) in enumerate(rows, start=1)
    ]


@router.get("/articles", response_model=list[ArticleOut])
async def list_articles(db: AsyncSession = Depends(get_db)) -> list[ArticleOut]:
    articles = (
        await db.scalars(
            select(Article)
            .options(selectinload(Article.author))
            .order_by(Article.created_at.desc(), Article.id.desc())
        )
    ).all()
    return [await article_out(db, article) for article in articles]


@router.post("/articles", response_model=ArticleOut, status_code=status.HTTP_201_CREATED)
async def create_article(
    payload: ArticleInput,
    _: Annotated[None, Depends(require_csrf)],
    account: Account = Depends(current_account),
    db: AsyncSession = Depends(get_db),
) -> ArticleOut:
    article = Article(
        title=payload.title.strip(),
        body=payload.body.strip(),
        author=account,
    )
    db.add(article)
    await db.commit()
    await db.refresh(article)
    return await article_out(db, article)


@router.get("/articles/{article_id}", response_model=ArticleDetailOut)
async def get_article(article_id: int, db: AsyncSession = Depends(get_db)) -> ArticleDetailOut:
    article = await db.scalar(
        select(Article)
        .where(Article.id == article_id)
        .options(
            selectinload(Article.author),
            selectinload(Article.comments).selectinload(ArticleComment.author),
        )
    )
    if article is None:
        raise HTTPException(status_code=404, detail="Article not found.")
    base = await article_out(db, article)
    comments = [
        ArticleCommentOut(
            id=comment.id,
            body=comment.body,
            created_at=comment.created_at,
            author=user_out(comment.author),
        )
        for comment in sorted(article.comments, key=lambda item: (item.created_at, item.id))
    ]
    return ArticleDetailOut(**base.model_dump(), comments=comments)


@router.post(
    "/articles/{article_id}/comments",
    response_model=ArticleCommentOut,
    status_code=status.HTTP_201_CREATED,
)
async def create_article_comment(
    article_id: int,
    payload: ArticleCommentInput,
    _: Annotated[None, Depends(require_csrf)],
    account: Account = Depends(current_account),
    db: AsyncSession = Depends(get_db),
) -> ArticleCommentOut:
    article = await db.get(Article, article_id)
    if article is None:
        raise HTTPException(status_code=404, detail="Article not found.")
    comment = ArticleComment(
        article_id=article.id,
        author_id=account.id,
        body=payload.body.strip(),
        author=account,
    )
    db.add(comment)
    await db.commit()
    await db.refresh(comment)
    return ArticleCommentOut(
        id=comment.id,
        body=comment.body,
        created_at=comment.created_at,
        author=user_out(account),
    )


@router.get("/tasks", response_model=list[TaskOut])
async def list_tasks(
    account: Account | None = Depends(optional_account),
    db: AsyncSession = Depends(get_db),
) -> list[TaskOut]:
    tasks = (await db.scalars(select(Task).order_by(Task.id))).all()
    return [
        public_task(
            task,
            accepted=await accepted_count(db, task.id),
            solved=await task_solved_by_user(db, task.id, account.id if account else None),
        )
        for task in tasks
    ]


@router.get("/tasks/{task_id}", response_model=TaskOut)
async def get_task(
    task_id: int,
    account: Account | None = Depends(optional_account),
    db: AsyncSession = Depends(get_db),
) -> TaskOut:
    task = await db.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found.")
    return public_task(
        task,
        accepted=await accepted_count(db, task.id),
        solved=await task_solved_by_user(db, task.id, account.id if account else None),
    )


@router.post("/tasks/{task_id}/submissions")
async def submit_task_answer(
    task_id: int,
    payload: TaskAnswerInput,
    _: Annotated[None, Depends(require_csrf)],
    account: Account = Depends(current_account),
    db: AsyncSession = Depends(get_db),
) -> dict[str, bool | str]:
    task = await db.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found.")
    if payload.selected_option >= len(task.options):
        raise HTTPException(status_code=422, detail="Select an option provided for this task.")
    is_correct = payload.selected_option == task.correct_answer
    submission = await db.scalar(
        select(Submission).where(
            Submission.account_id == account.id,
            Submission.task_id == task.id,
        )
    )
    if submission is not None and submission.is_correct:
        return {
            "is_correct": True,
            "message": "Задача уже решена.",
            "explanation": task.explanation,
        }
    if submission is None:
        submission = Submission(
            account_id=account.id,
            task_id=task.id,
            selected_option=payload.selected_option,
            response_text=payload.response_text.strip(),
            is_correct=is_correct,
        )
        db.add(submission)
    else:
        submission.selected_option = payload.selected_option
        submission.response_text = payload.response_text.strip()
        submission.is_correct = is_correct
        submission.submitted_at = datetime.now(UTC)
    await db.commit()
    return {
        "is_correct": is_correct,
        "message": "Ответ принят." if is_correct else "Ответ неверный. Попробуйте ещё раз.",
        "explanation": task.explanation if is_correct else "",
    }


@router.get("/forum/topics", response_model=list[ForumTopicOut])
async def list_topics(db: AsyncSession = Depends(get_db)) -> list[ForumTopicOut]:
    topics = (
        await db.scalars(
            select(ForumTopic).options(selectinload(ForumTopic.author)).order_by(ForumTopic.created_at.desc())
        )
    ).all()
    return [await topic_out(db, topic) for topic in topics]


@router.post("/forum/topics", response_model=ForumTopicOut, status_code=status.HTTP_201_CREATED)
async def create_topic(
    payload: ForumTopicInput,
    _: Annotated[None, Depends(require_csrf)],
    account: Account = Depends(current_account),
    db: AsyncSession = Depends(get_db),
) -> ForumTopicOut:
    topic = ForumTopic(
        title=payload.title.strip(),
        body=payload.body.strip(),
        author_id=account.id,
        author=account,
    )
    db.add(topic)
    await db.commit()
    await db.refresh(topic)
    return await topic_out(db, topic)


@router.get("/forum/topics/{topic_id}", response_model=ForumTopicDetailOut)
async def get_topic(topic_id: int, db: AsyncSession = Depends(get_db)) -> ForumTopicDetailOut:
    topic = await db.scalar(
        select(ForumTopic)
        .where(ForumTopic.id == topic_id)
        .options(
            selectinload(ForumTopic.author),
            selectinload(ForumTopic.comments).selectinload(ForumComment.author),
        )
    )
    if topic is None:
        raise HTTPException(status_code=404, detail="Topic not found.")
    base = await topic_out(db, topic)
    comments = [
        ForumCommentOut(
            id=comment.id,
            body=comment.body,
            created_at=comment.created_at,
            author=user_out(comment.author),
        )
        for comment in sorted(topic.comments, key=lambda item: (item.created_at, item.id))
    ]
    return ForumTopicDetailOut(**base.model_dump(), comments=comments)


@router.post(
    "/forum/topics/{topic_id}/comments",
    response_model=ForumCommentOut,
    status_code=status.HTTP_201_CREATED,
)
async def create_comment(
    topic_id: int,
    payload: ForumCommentInput,
    _: Annotated[None, Depends(require_csrf)],
    account: Account = Depends(current_account),
    db: AsyncSession = Depends(get_db),
) -> ForumCommentOut:
    topic = await db.get(ForumTopic, topic_id)
    if topic is None:
        raise HTTPException(status_code=404, detail="Topic not found.")
    comment = ForumComment(
        topic_id=topic_id,
        author_id=account.id,
        author=account,
        body=payload.body.strip(),
    )
    db.add(comment)
    await db.commit()
    await db.refresh(comment)
    return ForumCommentOut(
        id=comment.id,
        body=comment.body,
        created_at=comment.created_at,
        author=user_out(account),
    )


@router.get("/admin/users", response_model=list[UserOut])
async def admin_list_users(
    _: Account = Depends(administrator),
    db: AsyncSession = Depends(get_db),
) -> list[UserOut]:
    accounts = (await db.scalars(select(Account).order_by(Account.id))).all()
    return [user_out(account) for account in accounts]


@router.get("/admin/tasks", response_model=list[TaskAdminOut])
async def admin_list_tasks(
    _: Account = Depends(administrator),
    db: AsyncSession = Depends(get_db),
) -> list[TaskAdminOut]:
    tasks = (await db.scalars(select(Task).order_by(Task.id))).all()
    result = []
    for task in tasks:
        result.append(
            TaskAdminOut(
                id=task.id,
                title=task.title,
                topic=task.topic,
                description=task.description,
                options=task.options,
                explanation=task.explanation,
                has_explanation=bool(task.explanation),
                difficulty=task.difficulty,
                solvability=task.solvability,
                accepted=await accepted_count(db, task.id),
                solved=False,
                correct_answer=task.correct_answer,
            )
        )
    return result


@router.get("/admin/topics", response_model=list[ForumTopicDetailOut])
async def admin_list_topics(
    _: Account = Depends(administrator),
    db: AsyncSession = Depends(get_db),
) -> list[ForumTopicDetailOut]:
    topics = (
        await db.scalars(
            select(ForumTopic)
            .options(
                selectinload(ForumTopic.author),
                selectinload(ForumTopic.comments).selectinload(ForumComment.author),
            )
            .order_by(ForumTopic.created_at.desc())
        )
    ).all()
    result = []
    for topic in topics:
        base = await topic_out(db, topic)
        comments = [
            ForumCommentOut(
                id=comment.id,
                body=comment.body,
                created_at=comment.created_at,
                author=user_out(comment.author),
            )
            for comment in sorted(topic.comments, key=lambda item: (item.created_at, item.id))
        ]
        result.append(ForumTopicDetailOut(**base.model_dump(), comments=comments))
    return result


@router.delete("/admin/users/{account_id}", status_code=status.HTTP_204_NO_CONTENT)
async def admin_delete_user(
    account_id: int,
    _: Annotated[None, Depends(require_csrf)],
    administrator_account: Account = Depends(administrator),
    db: AsyncSession = Depends(get_db),
) -> Response:
    account = await db.get(Account, account_id)
    if account is None:
        raise HTTPException(status_code=404, detail="User not found.")
    if account.id == administrator_account.id:
        raise HTTPException(status_code=400, detail="You cannot delete your own account.")
    if account.is_admin:
        admin_count = int(
            await db.scalar(
                select(func.count(Account.id)).where(
                    Account.is_admin.is_(True), Account.is_active.is_(True)
                )
            )
            or 0
        )
        if admin_count <= 1:
            raise HTTPException(status_code=409, detail="The last administrator cannot be deleted.")
    await db.delete(account)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/admin/admins", response_model=UserOut, status_code=status.HTTP_201_CREATED)
async def admin_create_admin(
    payload: AdminRegistrationInput,
    _: Annotated[None, Depends(require_csrf)],
    admin: Account = Depends(administrator),
    db: AsyncSession = Depends(get_db),
) -> UserOut:
    del admin
    account = Account(
        username=payload.username.lower(),
        password_hash=hash_password(payload.password),
        full_name=payload.full_name.strip(),
        is_admin=True,
    )
    db.add(account)
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(status_code=409, detail="This username is already registered.") from exc
    await db.refresh(account)
    return user_out(account)


@router.post("/admin/tasks", response_model=TaskAdminOut, status_code=status.HTTP_201_CREATED)
async def admin_create_task(
    payload: TaskInput,
    _: Annotated[None, Depends(require_csrf)],
    admin: Account = Depends(administrator),
    db: AsyncSession = Depends(get_db),
) -> TaskAdminOut:
    del admin
    task = Task(**payload.model_dump())
    db.add(task)
    await db.commit()
    await db.refresh(task)
    return TaskAdminOut(
        id=task.id,
        title=task.title,
        topic=task.topic,
        description=task.description,
        options=task.options,
        explanation=task.explanation,
        has_explanation=bool(task.explanation),
        difficulty=task.difficulty,
        solvability=task.solvability,
        accepted=0,
        solved=False,
        correct_answer=task.correct_answer,
    )


@router.put("/admin/tasks/{task_id}", response_model=TaskAdminOut)
async def admin_update_task(
    task_id: int,
    payload: TaskInput,
    _: Annotated[None, Depends(require_csrf)],
    admin: Account = Depends(administrator),
    db: AsyncSession = Depends(get_db),
) -> TaskAdminOut:
    del admin
    task = await db.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found.")
    for field, value in payload.model_dump().items():
        setattr(task, field, value)
    await db.commit()
    await db.refresh(task)
    return TaskAdminOut(
        id=task.id,
        title=task.title,
        topic=task.topic,
        description=task.description,
        options=task.options,
        explanation=task.explanation,
        has_explanation=bool(task.explanation),
        difficulty=task.difficulty,
        solvability=task.solvability,
        accepted=await accepted_count(db, task.id),
        solved=False,
        correct_answer=task.correct_answer,
    )


@router.delete("/admin/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def admin_delete_task(
    task_id: int,
    _: Annotated[None, Depends(require_csrf)],
    admin: Account = Depends(administrator),
    db: AsyncSession = Depends(get_db),
) -> Response:
    del admin
    task = await db.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found.")
    await db.delete(task)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete("/admin/topics/{topic_id}", status_code=status.HTTP_204_NO_CONTENT)
async def admin_delete_topic(
    topic_id: int,
    _: Annotated[None, Depends(require_csrf)],
    admin: Account = Depends(administrator),
    db: AsyncSession = Depends(get_db),
) -> Response:
    del admin
    topic = await db.get(ForumTopic, topic_id)
    if topic is None:
        raise HTTPException(status_code=404, detail="Topic not found.")
    await db.delete(topic)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete("/admin/comments/{comment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def admin_delete_comment(
    comment_id: int,
    _: Annotated[None, Depends(require_csrf)],
    admin: Account = Depends(administrator),
    db: AsyncSession = Depends(get_db),
) -> Response:
    del admin
    comment = await db.get(ForumComment, comment_id)
    if comment is None:
        raise HTTPException(status_code=404, detail="Comment not found.")
    await db.delete(comment)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
