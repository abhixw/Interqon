from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import current_user, parse_uuid
from ..models import Bookmark, GeneratedQuestion, Question, Subject, Topic, User
from ..schemas import (
    BookmarkGenerated,
    BookmarkQuestion,
    BookmarksOut,
    BookmarkState,
    BookmarkTopic,
    QuestionRef,
)
from .common import generated_out, question_out, topic_refs

router = APIRouter(prefix="/bookmarks", tags=["bookmarks"])
Kind = Literal["topics", "questions", "generated"]


def _target(db: Session, user: User, kind: Kind, target_id: str):
    """Return (column, value) for a bookmark target the user may see, or 404."""
    if kind == "generated":
        gid = parse_uuid(target_id)
        g = db.get(GeneratedQuestion, gid)
        if g is None or g.user_id != user.id:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Question not found.")
        return Bookmark.generated_question_id, gid
    if not target_id.isdigit():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Not found.")
    tid = int(target_id)
    model, column = (Topic, Bookmark.topic_id) if kind == "topics" else (Question, Bookmark.question_id)
    if db.get(model, tid) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Not found.")
    return column, tid


@router.get("", response_model=BookmarksOut)
def list_bookmarks(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(Bookmark).where(Bookmark.user_id == user.id).order_by(Bookmark.created_at.desc())).all()

    topic_rows = [b for b in rows if b.topic_id]
    topics = {t.id: t for t in db.scalars(select(Topic).where(Topic.id.in_([b.topic_id for b in topic_rows])))}
    refs = {r.id: r for r in topic_refs(db, user.id, list(topics.values()))}

    q_rows = [b for b in rows if b.question_id]
    q_data = {
        q.id: (q, t, s)
        for q, t, s in db.execute(
            select(Question, Topic, Subject)
            .join(Topic, Topic.id == Question.topic_id)
            .join(Subject, Subject.id == Topic.subject_id)
            .where(Question.id.in_([b.question_id for b in q_rows]))
        ).all()
    }
    q_bm = {b.question_id for b in q_rows}

    g_rows = [b for b in rows if b.generated_question_id]
    g_models = db.scalars(
        select(GeneratedQuestion).where(
            GeneratedQuestion.id.in_([b.generated_question_id for b in g_rows]), GeneratedQuestion.user_id == user.id
        )
    ).all()
    g_out = {g.id: g for g in generated_out(db, user.id, list(g_models))}

    return BookmarksOut(
        topics=[BookmarkTopic(bookmark_id=b.id, created_at=b.created_at, topic=refs[b.topic_id]) for b in topic_rows if b.topic_id in refs],
        questions=[
            BookmarkQuestion(
                bookmark_id=b.id,
                created_at=b.created_at,
                question=QuestionRef(
                    **question_out(q_data[b.question_id][0], q_bm).model_dump(),
                    topic_slug=q_data[b.question_id][1].slug,
                    topic_title=q_data[b.question_id][1].title,
                    subject_slug=q_data[b.question_id][2].slug,
                    subject_name=q_data[b.question_id][2].name,
                ),
            )
            for b in q_rows
            if b.question_id in q_data
        ],
        generated=[
            BookmarkGenerated(bookmark_id=b.id, created_at=b.created_at, question=g_out[b.generated_question_id])
            for b in g_rows
            if b.generated_question_id in g_out
        ],
    )


@router.post("/{kind}/{target_id}", response_model=BookmarkState)
def add_bookmark(kind: Kind, target_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    column, value = _target(db, user, kind, target_id)
    if db.scalar(select(Bookmark.id).where(Bookmark.user_id == user.id, column == value)) is None:
        db.add(Bookmark(user_id=user.id, **{column.key: value}))
        try:
            db.commit()
        except IntegrityError:  # a concurrent request created it first
            db.rollback()
    return BookmarkState(bookmarked=True)


@router.delete("/{kind}/{target_id}", response_model=BookmarkState)
def remove_bookmark(kind: Kind, target_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    column, value = _target(db, user, kind, target_id)
    b = db.scalar(select(Bookmark).where(Bookmark.user_id == user.id, column == value))
    if b is not None:
        db.delete(b)
        db.commit()
    return BookmarkState(bookmarked=False)
