import re
from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import current_user
from ..models import Bookmark, Question, Subject, Topic, TopicProgress, User
from ..schemas import SearchHit, SearchOut
from .generated import query_generated

router = APIRouter(prefix="/search", tags=["search"])


def _snippet(text: str, q: str, width: int = 160) -> str:
    plain = re.sub(r"[`*#>_\[\]]", "", text or "")
    plain = re.sub(r"\s+", " ", plain).strip()
    i = plain.lower().find(q.lower()) if q else -1
    if i < 0:
        return plain[:width] + ("…" if len(plain) > width else "")
    start = max(0, i - width // 3)
    end = min(len(plain), start + width)
    return ("…" if start else "") + plain[start:end] + ("…" if end < len(plain) else "")


@router.get("", response_model=SearchOut)
def search(
    q: str = Query(default="", max_length=200),
    type: Literal["all", "subject", "topic", "question", "generated"] = "all",
    subject: str | None = None,
    difficulty: Literal["Easy", "Medium", "Hard"] | None = None,
    status: Literal["completed", "pending"] | None = None,
    bookmarked: bool | None = None,
    category: Literal["resume", "technology", "project", "cross_tech"] | None = None,
    limit: int = Query(default=60, ge=1, le=200),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    q = q.strip()
    like = f"%{q}%"
    hits: list[SearchHit] = []
    filters_only = not q and (subject or difficulty or status or bookmarked is not None or category)
    if not q and not filters_only:
        return SearchOut(query=q, total=0, hits=[])

    done = set(db.scalars(select(TopicProgress.topic_id).where(TopicProgress.user_id == user.id, TopicProgress.status == "completed")))
    topic_bm = set(db.scalars(select(Bookmark.topic_id).where(Bookmark.user_id == user.id, Bookmark.topic_id.is_not(None))))
    q_bm = set(db.scalars(select(Bookmark.question_id).where(Bookmark.user_id == user.id, Bookmark.question_id.is_not(None))))
    content_filters_apply = category is None  # category only exists on generated questions

    if type in ("all", "subject") and q and not (difficulty or status or bookmarked is not None or category):
        stmt = select(Subject).where(or_(Subject.name.ilike(like), Subject.short_name.ilike(like), Subject.description.ilike(like)))
        if subject:
            stmt = stmt.where(Subject.slug == subject)
        for s in db.scalars(stmt.order_by(Subject.position)):
            hits.append(SearchHit(type="subject", id=s.slug, title=s.name, snippet=_snippet(s.description, q), subject_slug=s.slug, subject_name=s.name))

    if type in ("all", "topic") and content_filters_apply:
        stmt = select(Topic, Subject).join(Subject, Subject.id == Topic.subject_id)
        if q:
            stmt = stmt.where(or_(Topic.title.ilike(like), Topic.overview.ilike(like), Topic.explanation.ilike(like)))
        if subject:
            stmt = stmt.where(Subject.slug == subject)
        if difficulty:
            stmt = stmt.where(Topic.difficulty == difficulty)
        if status:
            stmt = stmt.where(Topic.id.in_(done) if status == "completed" else Topic.id.not_in(done))
        if bookmarked is not None:
            stmt = stmt.where(Topic.id.in_(topic_bm) if bookmarked else Topic.id.not_in(topic_bm))
        for t, s in db.execute(stmt.order_by(Subject.position, Topic.position).limit(limit)).all():
            st = "completed" if t.id in done else "pending"
            body = t.overview if not q or q.lower() in (t.title + t.overview).lower() else t.explanation
            hits.append(SearchHit(type="topic", id=str(t.id), title=t.title, snippet=_snippet(body, q), subject_slug=s.slug,
                                  subject_name=s.name, topic_slug=t.slug, topic_title=t.title, difficulty=t.difficulty,
                                  status=st, bookmarked=t.id in topic_bm))

    if type in ("all", "question") and content_filters_apply:
        stmt = select(Question, Topic, Subject).join(Topic, Topic.id == Question.topic_id).join(Subject, Subject.id == Topic.subject_id)
        if q:
            stmt = stmt.where(or_(Question.prompt.ilike(like), Question.answer.ilike(like), Question.example.ilike(like)))
        if subject:
            stmt = stmt.where(Subject.slug == subject)
        if difficulty:
            stmt = stmt.where(Question.difficulty == difficulty)
        if status:
            stmt = stmt.where(Topic.id.in_(done) if status == "completed" else Topic.id.not_in(done))
        if bookmarked is not None:
            stmt = stmt.where(Question.id.in_(q_bm) if bookmarked else Question.id.not_in(q_bm))
        for qq, t, s in db.execute(stmt.order_by(Subject.position, Topic.position, Question.position).limit(limit)).all():
            st = "completed" if t.id in done else "pending"
            body = qq.answer if qq.kind != "problem" else (qq.details or {}).get("statement", qq.answer)
            hits.append(SearchHit(type="question", id=str(qq.id), title=qq.prompt, snippet=_snippet(body, q), subject_slug=s.slug,
                                  subject_name=s.name, topic_slug=t.slug, topic_title=t.title, difficulty=qq.difficulty,
                                  status=st, bookmarked=qq.id in q_bm))

    if type in ("all", "generated") and not subject:
        for g in query_generated(db, user, q=q or None, difficulty=difficulty, category=category, bookmarked=bookmarked,
                                 completed=None if status is None else status == "completed", limit=limit):
            hits.append(SearchHit(type="generated", id=str(g.id), title=g.question, snippet=_snippet(g.evidence or g.rationale, q),
                                  difficulty=g.difficulty, status="completed" if g.completed else "pending",
                                  bookmarked=g.bookmarked, category=g.category, grounding=g.grounding,
                                  resume_id=str(g.resume_id), subject_name=g.resume_filename))

    return SearchOut(query=q, total=len(hits), hits=hits[: limit * 2])
