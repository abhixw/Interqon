from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import current_user
from ..models import Topic, TopicProgress, User
from ..schemas import ProgressIn, TopicProgressOut

router = APIRouter(prefix="/progress", tags=["progress"])


@router.put("/topics/{topic_id}", response_model=TopicProgressOut)
def set_topic_status(topic_id: int, body: ProgressIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if db.get(Topic, topic_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Topic not found.")
    p = db.get(TopicProgress, (user.id, topic_id))
    if p is None:
        p = TopicProgress(user_id=user.id, topic_id=topic_id, last_viewed_at=datetime.now(timezone.utc))
        db.add(p)
    if body.status == "completed" and p.status != "completed":
        p.completed_at = datetime.now(timezone.utc)
    elif body.status == "pending":
        p.completed_at = None
    p.status = body.status
    db.commit()
    return TopicProgressOut(topic_id=topic_id, status=p.status, completed_at=p.completed_at)
