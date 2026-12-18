from __future__ import annotations

from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

Username = Annotated[str, Field(min_length=3, max_length=32, pattern=r"^[a-zA-Z0-9_.-]+$")]
Password = Annotated[str, Field(min_length=12, max_length=128)]
ShortText = Annotated[str, Field(min_length=1, max_length=180)]
LongText = Annotated[str, Field(min_length=1, max_length=10_000)]


class LoginInput(BaseModel):
    username: Username
    password: Annotated[str, Field(min_length=1, max_length=128)]


class RegistrationInput(LoginInput):
    full_name: Annotated[str, Field(min_length=1, max_length=120)]
    password: Password


class UserProfileUpdate(BaseModel):
    full_name: Annotated[str, Field(min_length=1, max_length=120)] | None = None
    bio: Annotated[str, Field(max_length=1000)] | None = None


class AdminRegistrationInput(RegistrationInput):
    password: Password


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    full_name: str
    bio: str
    is_admin: bool
    avatar_url: str | None


class TaskInput(BaseModel):
    title: ShortText
    topic: Annotated[str, Field(min_length=1, max_length=100)]
    description: LongText
    options: Annotated[list[Annotated[str, Field(min_length=1, max_length=300)]], Field(min_length=2, max_length=8)]
    correct_answer: int = Field(ge=0)
    explanation: Annotated[str, Field(max_length=10_000)] = ""
    difficulty: int = Field(default=1, ge=1, le=100)
    solvability: int = Field(default=50, ge=0, le=100)

    @model_validator(mode="after")
    def correct_answer_is_an_option(self) -> TaskInput:
        if self.correct_answer >= len(self.options):
            raise ValueError("correct_answer must point to an existing option.")
        return self


class TaskOut(BaseModel):
    id: int
    title: str
    topic: str
    description: str
    options: list[str]
    explanation: str
    has_explanation: bool
    difficulty: int
    solvability: int
    accepted: int
    solved: bool


class TaskAdminOut(TaskOut):
    correct_answer: int


class TaskAnswerInput(BaseModel):
    selected_option: int = Field(ge=0, le=7)
    response_text: Annotated[str, Field(max_length=10_000)] = ""


class ForumTopicInput(BaseModel):
    title: ShortText
    body: LongText


class ForumCommentInput(BaseModel):
    body: LongText


class ForumCommentOut(BaseModel):
    id: int
    body: str
    created_at: datetime
    author: UserOut


class ForumTopicOut(BaseModel):
    id: int
    title: str
    body: str
    created_at: datetime
    author: UserOut
    comment_count: int


class ForumTopicDetailOut(ForumTopicOut):
    comments: list[ForumCommentOut]


class SubmissionOut(BaseModel):
    id: int
    task_id: int
    task_title: str
    selected_option: int
    is_correct: bool
    submitted_at: datetime


class ArticleInput(BaseModel):
    title: Annotated[str, Field(min_length=5, max_length=180)]
    body: Annotated[str, Field(min_length=30, max_length=20_000)]

    @field_validator("title", "body")
    @classmethod
    def content_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Content must not be blank.")
        return value


class ArticleCommentInput(BaseModel):
    body: Annotated[str, Field(min_length=1, max_length=10_000)]

    @field_validator("body")
    @classmethod
    def comment_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Comment must not be blank.")
        return value


class ArticleCommentOut(BaseModel):
    id: int
    body: str
    created_at: datetime
    author: UserOut


class ArticleOut(BaseModel):
    id: int
    title: str
    body: str
    created_at: datetime
    author: UserOut | None
    comment_count: int


class ArticleDetailOut(ArticleOut):
    comments: list[ArticleCommentOut]


class RatingEntryOut(BaseModel):
    rank: int
    full_name: str
    username: str
    solved_count: int
