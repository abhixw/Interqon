import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

Difficulty = Literal["Easy", "Medium", "Hard"]
Status = Literal["pending", "completed"]
Category = Literal["resume", "technology", "project", "cross_tech"]
Grounding = Literal["resume", "inferred"]


class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ---------- auth ----------


class RegisterIn(BaseModel):
    email: EmailStr
    name: str = Field(min_length=1, max_length=120)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("name")
    @classmethod
    def strip_name(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Name can't be blank")
        return v

    @field_validator("password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        if v.isdigit() or v.isalpha():
            raise ValueError("Use a mix of letters and numbers or symbols")
        return v


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class UserOut(ORM):
    id: uuid.UUID
    email: str
    name: str


# ---------- curated content ----------


class SubjectSummary(BaseModel):
    slug: str
    name: str
    short_name: str
    description: str
    topic_count: int
    completed_count: int
    bookmarked_count: int
    progress: int  # 0-100


class TopicListItem(BaseModel):
    id: int
    slug: str
    title: str
    difficulty: str
    position: int
    overview: str
    question_count: int
    status: Status
    bookmarked: bool
    last_viewed_at: datetime | None


class SubjectDetail(SubjectSummary):
    topics: list[TopicListItem]


class QuestionOut(BaseModel):
    id: int
    key: str
    kind: str
    prompt: str
    answer: str
    example: str
    example_lang: str
    difficulty: str
    follow_ups: list[str]
    details: dict
    bookmarked: bool


class SubjectRef(BaseModel):
    slug: str
    name: str
    short_name: str


class TopicNav(BaseModel):
    slug: str
    title: str
    subject_slug: str


class TopicDetail(BaseModel):
    id: int
    slug: str
    title: str
    difficulty: str
    overview: str
    explanation: str
    concepts: list[str]
    subject: SubjectRef
    position: int
    total: int
    questions: list[QuestionOut]
    status: Status
    bookmarked: bool
    completed_at: datetime | None
    prev: TopicNav | None
    next: TopicNav | None


class ProgressIn(BaseModel):
    status: Status


class TopicProgressOut(BaseModel):
    topic_id: int
    status: Status
    completed_at: datetime | None


class TopicRef(BaseModel):
    id: int
    slug: str
    title: str
    difficulty: str
    subject_slug: str
    subject_name: str
    status: Status
    last_viewed_at: datetime | None = None


# ---------- generated questions ----------


class GeneratedOut(BaseModel):
    id: uuid.UUID
    resume_id: uuid.UUID
    run_id: uuid.UUID
    category: str
    difficulty: str
    question: str
    grounding: str
    evidence: str
    rationale: str
    technologies: list[str]
    follow_ups: list[str]
    user_answer: str
    answer_follow_ups: list[str]
    completed: bool
    bookmarked: bool
    collection_ids: list[uuid.UUID]
    created_at: datetime
    resume_filename: str = ""


class GeneratedPatch(BaseModel):
    completed: bool


class FollowUpIn(BaseModel):
    answer: str = Field(min_length=10, max_length=5000)


class GenerateIn(BaseModel):
    categories: list[Category] = Field(default=["resume", "technology", "project", "cross_tech"], min_length=1)
    difficulties: list[Difficulty] = Field(default=["Easy", "Medium", "Hard"], min_length=1)
    count: int = Field(default=16, ge=4, le=30)
    focus: str = Field(default="", max_length=200)


# ---------- resumes ----------


class RunOut(BaseModel):
    id: uuid.UUID
    created_at: datetime
    model: str
    params: dict
    question_count: int


class ResumeSummary(BaseModel):
    id: uuid.UUID
    filename: str
    size_bytes: int
    page_count: int
    status: str
    created_at: datetime
    question_count: int
    completed_count: int
    technology_count: int


class ResumeDetail(ResumeSummary):
    analysis: dict
    error: str
    text: str
    runs: list[RunOut]
    llm_configured: bool


# ---------- bookmarks ----------


class QuestionRef(QuestionOut):
    topic_slug: str
    topic_title: str
    subject_slug: str
    subject_name: str


class BookmarkTopic(BaseModel):
    bookmark_id: int
    created_at: datetime
    topic: TopicRef


class BookmarkQuestion(BaseModel):
    bookmark_id: int
    created_at: datetime
    question: QuestionRef


class BookmarkGenerated(BaseModel):
    bookmark_id: int
    created_at: datetime
    question: GeneratedOut


class BookmarksOut(BaseModel):
    topics: list[BookmarkTopic]
    questions: list[BookmarkQuestion]
    generated: list[BookmarkGenerated]


class BookmarkState(BaseModel):
    bookmarked: bool


# ---------- collections ----------


class CollectionIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: str = Field(default="", max_length=500)

    @field_validator("name")
    @classmethod
    def strip_name(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Name can't be blank")
        return v


class CollectionPatch(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=500)


class CollectionOut(BaseModel):
    id: uuid.UUID
    name: str
    description: str
    created_at: datetime
    item_count: int
    completed_count: int


class CollectionDetail(CollectionOut):
    items: list[GeneratedOut]


# ---------- dashboard & search ----------


class DashboardTotals(BaseModel):
    topics: int
    completed: int
    pending: int
    bookmarked_topics: int
    bookmarked_questions: int
    bookmarked_generated: int
    resumes: int
    generated_questions: int
    generated_completed: int


class DashboardOut(BaseModel):
    totals: DashboardTotals
    overall_progress: int
    subjects: list[SubjectSummary]
    recent: list[TopicRef]
    continue_learning: TopicRef | None
    recent_generated: list[GeneratedOut]
    resumes: list[ResumeSummary]


class SearchHit(BaseModel):
    type: Literal["subject", "topic", "question", "generated"]
    id: str
    title: str
    snippet: str
    subject_slug: str = ""
    subject_name: str = ""
    topic_slug: str = ""
    topic_title: str = ""
    difficulty: str = ""
    status: str = ""
    bookmarked: bool = False
    category: str = ""
    grounding: str = ""
    resume_id: str = ""


class SearchOut(BaseModel):
    query: str
    total: int
    hits: list[SearchHit]
