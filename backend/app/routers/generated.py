import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import current_user, llm_rate_limit, parse_uuid
from ..models import Bookmark, GeneratedQuestion, Resume, User
from ..schemas import FollowUpIn, GeneratedOut, GeneratedPatch
from ..services.llm import LLMClient, get_llm
from ..services.question_generator import follow_ups_for_answer
from .common import generated_out

router = APIRouter(prefix="/generated", tags=["generated questions"])


def query_generated(
    db: Session,
    user: User,
    *,
    resume_id: uuid.UUID | None = None,
    run_id: uuid.UUID | None = None,
    category: str | None = None,
    difficulty: str | None = None,
    grounding: str | None = None,
    completed: bool | None = None,
    bookmarked: bool | None = None,
    q: str | None = None,
    limit: int = 500,
) -> list[GeneratedOut]:
    stmt = select(GeneratedQuestion).where(GeneratedQuestion.user_id == user.id)
    if resume_id:
        stmt = stmt.where(GeneratedQuestion.resume_id == resume_id)
    if run_id:
        stmt = stmt.where(GeneratedQuestion.run_id == run_id)
    if category:
        stmt = stmt.where(GeneratedQuestion.category == category)
    if difficulty:
        stmt = stmt.where(GeneratedQuestion.difficulty == difficulty)
    if grounding:
        stmt = stmt.where(GeneratedQuestion.grounding == grounding)
    if completed is not None:
        stmt = stmt.where(GeneratedQuestion.completed.is_(completed))
    if bookmarked is not None:
        sub = select(Bookmark.generated_question_id).where(Bookmark.user_id == user.id, Bookmark.generated_question_id.is_not(None))
        stmt = stmt.where(GeneratedQuestion.id.in_(sub) if bookmarked else GeneratedQuestion.id.not_in(sub))
    if q:
        like = f"%{q.strip()}%"
        stmt = stmt.where(or_(GeneratedQuestion.question.ilike(like), GeneratedQuestion.evidence.ilike(like)))
    stmt = stmt.order_by(GeneratedQuestion.created_at.desc(), GeneratedQuestion.position).limit(limit)
    return generated_out(db, user.id, list(db.scalars(stmt)))


def own_generated(db: Session, user: User, gid: str) -> GeneratedQuestion:
    g = db.get(GeneratedQuestion, parse_uuid(gid))
    if g is None or g.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Question not found.")
    return g


@router.get("", response_model=list[GeneratedOut])
def list_generated(
    resume_id: str | None = None,
    category: str | None = None,
    difficulty: str | None = None,
    grounding: str | None = None,
    completed: bool | None = None,
    bookmarked: bool | None = None,
    q: str | None = Query(default=None, max_length=200),
    limit: int = Query(default=200, ge=1, le=500),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    return query_generated(
        db, user, resume_id=parse_uuid(resume_id) if resume_id else None, category=category, difficulty=difficulty,
        grounding=grounding, completed=completed, bookmarked=bookmarked, q=q, limit=limit,
    )


@router.patch("/{gid}", response_model=GeneratedOut)
def update_generated(gid: str, body: GeneratedPatch, user: User = Depends(current_user), db: Session = Depends(get_db)):
    g = own_generated(db, user, gid)
    g.completed = body.completed
    db.commit()
    return generated_out(db, user.id, [g])[0]


@router.post("/{gid}/follow-ups", response_model=GeneratedOut)
def answer_follow_ups(
    gid: str,
    body: FollowUpIn,
    user: User = Depends(llm_rate_limit),
    db: Session = Depends(get_db),
    llm: LLMClient = Depends(get_llm),
):
    g = own_generated(db, user, gid)
    resume = db.get(Resume, g.resume_id)
    g.answer_follow_ups = follow_ups_for_answer(question=g.question, answer=body.answer, resume_text=resume.text, llm=llm)
    g.user_answer = body.answer.strip()
    db.commit()
    return generated_out(db, user.id, [g])[0]
