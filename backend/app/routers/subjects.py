from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import current_user
from ..models import Bookmark, Question, Subject, Topic, TopicProgress, User
from ..schemas import SubjectDetail, SubjectRef, SubjectSummary, TopicDetail, TopicListItem, TopicNav
from .common import bookmarked_ids, progress_map, question_out, subject_summaries

router = APIRouter(prefix="/subjects", tags=["subjects"])


def _subject_or_404(db: Session, slug: str) -> Subject:
    subject = db.scalar(select(Subject).where(Subject.slug == slug))
    if subject is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Subject not found.")
    return subject


@router.get("", response_model=list[SubjectSummary])
def list_subjects(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return subject_summaries(db, user.id)


@router.get("/{slug}", response_model=SubjectDetail)
def get_subject(slug: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    subject = _subject_or_404(db, slug)
    summary = next(s for s in subject_summaries(db, user.id) if s.slug == slug)
    topics = subject.topics
    qcounts = dict(
        db.execute(
            select(Question.topic_id, func.count())
            .where(Question.topic_id.in_([t.id for t in topics]))
            .group_by(Question.topic_id)
        ).all()
    )
    pm = progress_map(db, user.id, [t.id for t in topics])
    bm = bookmarked_ids(db, user.id, Bookmark.topic_id)
    items = [
        TopicListItem(
            id=t.id,
            slug=t.slug,
            title=t.title,
            difficulty=t.difficulty,
            position=t.position,
            overview=t.overview,
            question_count=qcounts.get(t.id, 0),
            status=pm[t.id].status if t.id in pm else "pending",
            bookmarked=t.id in bm,
            last_viewed_at=pm[t.id].last_viewed_at if t.id in pm else None,
        )
        for t in topics
    ]
    return SubjectDetail(**summary.model_dump(), topics=items)


@router.get("/{slug}/topics/{topic_slug}", response_model=TopicDetail)
def get_topic(slug: str, topic_slug: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    subject = _subject_or_404(db, slug)
    topic = db.scalar(select(Topic).where(Topic.subject_id == subject.id, Topic.slug == topic_slug))
    if topic is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Topic not found.")

    # Record the view (drives "recently studied" and "continue learning").
    progress = db.get(TopicProgress, (user.id, topic.id))
    if progress is None:
        progress = TopicProgress(user_id=user.id, topic_id=topic.id, status="pending")
        db.add(progress)
    progress.last_viewed_at = datetime.now(timezone.utc)
    db.commit()

    # Previous / next across the whole curriculum, in subject then topic order.
    ordered = db.execute(
        select(Topic.slug, Topic.title, Subject.slug)
        .join(Subject, Subject.id == Topic.subject_id)
        .order_by(Subject.position, Topic.position)
    ).all()
    idx = next(i for i, row in enumerate(ordered) if row[0] == topic.slug and row[2] == subject.slug)
    nav = lambda row: TopicNav(slug=row[0], title=row[1], subject_slug=row[2]) if row else None  # noqa: E731

    qbm = bookmarked_ids(db, user.id, Bookmark.question_id)
    tbm = db.scalar(select(Bookmark.id).where(Bookmark.user_id == user.id, Bookmark.topic_id == topic.id))
    return TopicDetail(
        id=topic.id,
        slug=topic.slug,
        title=topic.title,
        difficulty=topic.difficulty,
        overview=topic.overview,
        explanation=topic.explanation,
        concepts=topic.concepts or [],
        subject=SubjectRef(slug=subject.slug, name=subject.name, short_name=subject.short_name),
        position=topic.position + 1,
        total=len(subject.topics),
        questions=[question_out(q, qbm) for q in topic.questions],
        status=progress.status,
        bookmarked=tbm is not None,
        completed_at=progress.completed_at,
        prev=nav(ordered[idx - 1]) if idx > 0 else None,
        next=nav(ordered[idx + 1]) if idx + 1 < len(ordered) else None,
    )
