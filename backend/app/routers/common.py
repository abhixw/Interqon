"""Queries and serialisers shared by several routers."""

import uuid
from collections.abc import Iterable

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..models import (
    Bookmark,
    CollectionItem,
    Collection,
    GeneratedQuestion,
    Question,
    Resume,
    Subject,
    Topic,
    TopicProgress,
)
from ..schemas import GeneratedOut, QuestionOut, ResumeSummary, SubjectSummary, TopicRef


def progress_map(db: Session, user_id: uuid.UUID, topic_ids: Iterable[int] | None = None) -> dict[int, TopicProgress]:
    q = select(TopicProgress).where(TopicProgress.user_id == user_id)
    if topic_ids is not None:
        ids = list(topic_ids)
        if not ids:
            return {}
        q = q.where(TopicProgress.topic_id.in_(ids))
    return {p.topic_id: p for p in db.scalars(q)}


def bookmarked_ids(db: Session, user_id: uuid.UUID, column) -> set:
    return set(db.scalars(select(column).where(Bookmark.user_id == user_id, column.is_not(None))))


def subject_summaries(db: Session, user_id: uuid.UUID) -> list[SubjectSummary]:
    subjects = db.scalars(select(Subject).order_by(Subject.position)).all()
    topic_counts = dict(db.execute(select(Topic.subject_id, func.count()).group_by(Topic.subject_id)).all())
    completed = dict(
        db.execute(
            select(Topic.subject_id, func.count())
            .join(TopicProgress, TopicProgress.topic_id == Topic.id)
            .where(TopicProgress.user_id == user_id, TopicProgress.status == "completed")
            .group_by(Topic.subject_id)
        ).all()
    )
    bookmarked = dict(
        db.execute(
            select(Topic.subject_id, func.count())
            .join(Bookmark, Bookmark.topic_id == Topic.id)
            .where(Bookmark.user_id == user_id)
            .group_by(Topic.subject_id)
        ).all()
    )
    out = []
    for s in subjects:
        total = topic_counts.get(s.id, 0)
        done = completed.get(s.id, 0)
        out.append(
            SubjectSummary(
                slug=s.slug,
                name=s.name,
                short_name=s.short_name,
                description=s.description,
                topic_count=total,
                completed_count=done,
                bookmarked_count=bookmarked.get(s.id, 0),
                progress=round(done * 100 / total) if total else 0,
            )
        )
    return out


def question_out(q: Question, bookmarked: set[int]) -> QuestionOut:
    return QuestionOut(
        id=q.id,
        key=q.key,
        kind=q.kind,
        prompt=q.prompt,
        answer=q.answer,
        example=q.example,
        example_lang=q.example_lang,
        difficulty=q.difficulty,
        follow_ups=q.follow_ups or [],
        details=q.details or {},
        bookmarked=q.id in bookmarked,
    )


def topic_refs(db: Session, user_id: uuid.UUID, topics: list[Topic]) -> list[TopicRef]:
    pm = progress_map(db, user_id, [t.id for t in topics])
    subjects = {s.id: s for s in db.scalars(select(Subject).where(Subject.id.in_({t.subject_id for t in topics})))} if topics else {}
    return [
        TopicRef(
            id=t.id,
            slug=t.slug,
            title=t.title,
            difficulty=t.difficulty,
            subject_slug=subjects[t.subject_id].slug,
            subject_name=subjects[t.subject_id].name,
            status=pm[t.id].status if t.id in pm else "pending",
            last_viewed_at=pm[t.id].last_viewed_at if t.id in pm else None,
        )
        for t in topics
    ]


def generated_out(db: Session, user_id: uuid.UUID, rows: list[GeneratedQuestion]) -> list[GeneratedOut]:
    if not rows:
        return []
    ids = [r.id for r in rows]
    bm = set(
        db.scalars(
            select(Bookmark.generated_question_id).where(
                Bookmark.user_id == user_id, Bookmark.generated_question_id.in_(ids)
            )
        )
    )
    memberships: dict[uuid.UUID, list[uuid.UUID]] = {}
    for gid, cid in db.execute(
        select(CollectionItem.generated_question_id, CollectionItem.collection_id)
        .join(Collection, Collection.id == CollectionItem.collection_id)
        .where(Collection.user_id == user_id, CollectionItem.generated_question_id.in_(ids))
    ):
        memberships.setdefault(gid, []).append(cid)
    names = dict(db.execute(select(Resume.id, Resume.filename).where(Resume.id.in_({r.resume_id for r in rows}))).all())
    return [
        GeneratedOut(
            id=r.id,
            resume_id=r.resume_id,
            run_id=r.run_id,
            category=r.category,
            difficulty=r.difficulty,
            question=r.question,
            grounding=r.grounding,
            evidence=r.evidence,
            rationale=r.rationale,
            technologies=r.technologies or [],
            follow_ups=r.follow_ups or [],
            user_answer=r.user_answer,
            answer_follow_ups=r.answer_follow_ups or [],
            completed=r.completed,
            bookmarked=r.id in bm,
            collection_ids=memberships.get(r.id, []),
            created_at=r.created_at,
            resume_filename=names.get(r.resume_id, ""),
        )
        for r in rows
    ]


def resume_summaries(db: Session, resumes: list[Resume]) -> list[ResumeSummary]:
    if not resumes:
        return []
    ids = [r.id for r in resumes]
    counts = dict(
        db.execute(
            select(GeneratedQuestion.resume_id, func.count())
            .where(GeneratedQuestion.resume_id.in_(ids))
            .group_by(GeneratedQuestion.resume_id)
        ).all()
    )
    done_counts = dict(
        db.execute(
            select(GeneratedQuestion.resume_id, func.count())
            .where(GeneratedQuestion.resume_id.in_(ids), GeneratedQuestion.completed.is_(True))
            .group_by(GeneratedQuestion.resume_id)
        ).all()
    )
    out = []
    for r in resumes:
        skills = (r.analysis or {}).get("skills") or {}
        out.append(
            ResumeSummary(
                id=r.id,
                filename=r.filename,
                size_bytes=r.size_bytes,
                page_count=r.page_count,
                status=r.status,
                created_at=r.created_at,
                question_count=counts.get(r.id, 0),
                completed_count=done_counts.get(r.id, 0),
                technology_count=sum(len(v) for v in skills.values()),
            )
        )
    return out
