from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import current_user
from ..models import Bookmark, GeneratedQuestion, Resume, Subject, Topic, TopicProgress, User
from ..schemas import DashboardOut, DashboardTotals
from .common import generated_out, resume_summaries, subject_summaries, topic_refs

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("", response_model=DashboardOut)
def dashboard(user: User = Depends(current_user), db: Session = Depends(get_db)):
    subjects = subject_summaries(db, user.id)
    total = sum(s.topic_count for s in subjects)
    completed = sum(s.completed_count for s in subjects)

    def count(stmt) -> int:
        return db.scalar(stmt) or 0

    totals = DashboardTotals(
        topics=total,
        completed=completed,
        pending=total - completed,
        bookmarked_topics=count(select(func.count()).select_from(Bookmark).where(Bookmark.user_id == user.id, Bookmark.topic_id.is_not(None))),
        bookmarked_questions=count(select(func.count()).select_from(Bookmark).where(Bookmark.user_id == user.id, Bookmark.question_id.is_not(None))),
        bookmarked_generated=count(select(func.count()).select_from(Bookmark).where(Bookmark.user_id == user.id, Bookmark.generated_question_id.is_not(None))),
        resumes=count(select(func.count()).select_from(Resume).where(Resume.user_id == user.id)),
        generated_questions=count(select(func.count()).select_from(GeneratedQuestion).where(GeneratedQuestion.user_id == user.id)),
        generated_completed=count(
            select(func.count()).select_from(GeneratedQuestion).where(GeneratedQuestion.user_id == user.id, GeneratedQuestion.completed.is_(True))
        ),
    )

    recent_topics = db.scalars(
        select(Topic)
        .join(TopicProgress, TopicProgress.topic_id == Topic.id)
        .where(TopicProgress.user_id == user.id)
        .order_by(TopicProgress.last_viewed_at.desc())
        .limit(6)
    ).all()
    recent = topic_refs(db, user.id, list(recent_topics))

    # Continue learning: the most recently opened unfinished topic, otherwise the first
    # unfinished topic in curriculum order.
    continue_ref = next((r for r in recent if r.status != "completed"), None)
    if continue_ref is None:
        done_ids = select(TopicProgress.topic_id).where(TopicProgress.user_id == user.id, TopicProgress.status == "completed")
        nxt = db.scalar(
            select(Topic).join(Subject, Subject.id == Topic.subject_id).where(Topic.id.not_in(done_ids)).order_by(Subject.position, Topic.position).limit(1)
        )
        continue_ref = topic_refs(db, user.id, [nxt])[0] if nxt else None

    recent_generated = db.scalars(
        select(GeneratedQuestion).where(GeneratedQuestion.user_id == user.id).order_by(GeneratedQuestion.created_at.desc(), GeneratedQuestion.position).limit(5)
    ).all()
    resumes = db.scalars(select(Resume).where(Resume.user_id == user.id).order_by(Resume.created_at.desc()).limit(5)).all()

    return DashboardOut(
        totals=totals,
        overall_progress=round(completed * 100 / total) if total else 0,
        subjects=subjects,
        recent=recent,
        continue_learning=continue_ref,
        recent_generated=generated_out(db, user.id, list(recent_generated)),
        resumes=resume_summaries(db, list(resumes)),
    )
