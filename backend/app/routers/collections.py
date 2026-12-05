from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import current_user, parse_uuid
from ..models import Collection, CollectionItem, GeneratedQuestion, User
from ..schemas import CollectionDetail, CollectionIn, CollectionOut, CollectionPatch
from .common import generated_out
from .generated import own_generated

router = APIRouter(prefix="/collections", tags=["collections"])


def own_collection(db: Session, user: User, cid: str) -> Collection:
    c = db.get(Collection, parse_uuid(cid))
    if c is None or c.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Collection not found.")
    return c


def _summaries(db: Session, cols: list[Collection]) -> list[CollectionOut]:
    if not cols:
        return []
    ids = [c.id for c in cols]
    counts = dict(
        db.execute(select(CollectionItem.collection_id, func.count()).where(CollectionItem.collection_id.in_(ids)).group_by(CollectionItem.collection_id)).all()
    )
    done = dict(
        db.execute(
            select(CollectionItem.collection_id, func.count())
            .join(GeneratedQuestion, GeneratedQuestion.id == CollectionItem.generated_question_id)
            .where(CollectionItem.collection_id.in_(ids), GeneratedQuestion.completed.is_(True))
            .group_by(CollectionItem.collection_id)
        ).all()
    )
    return [
        CollectionOut(id=c.id, name=c.name, description=c.description, created_at=c.created_at,
                      item_count=counts.get(c.id, 0), completed_count=done.get(c.id, 0))
        for c in cols
    ]


def _commit_unique(db: Session) -> None:
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "You already have a collection with that name.")


@router.get("", response_model=list[CollectionOut])
def list_collections(user: User = Depends(current_user), db: Session = Depends(get_db)):
    cols = db.scalars(select(Collection).where(Collection.user_id == user.id).order_by(Collection.created_at.desc())).all()
    return _summaries(db, list(cols))


@router.post("", response_model=CollectionOut, status_code=status.HTTP_201_CREATED)
def create_collection(body: CollectionIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    c = Collection(user_id=user.id, name=body.name, description=body.description.strip())
    db.add(c)
    _commit_unique(db)
    return _summaries(db, [c])[0]


@router.get("/{cid}", response_model=CollectionDetail)
def get_collection(cid: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    c = own_collection(db, user, cid)
    rows = db.scalars(
        select(GeneratedQuestion)
        .join(CollectionItem, CollectionItem.generated_question_id == GeneratedQuestion.id)
        .where(CollectionItem.collection_id == c.id)
        .order_by(CollectionItem.added_at)
    ).all()
    return CollectionDetail(**_summaries(db, [c])[0].model_dump(), items=generated_out(db, user.id, list(rows)))


@router.patch("/{cid}", response_model=CollectionOut)
def update_collection(cid: str, body: CollectionPatch, user: User = Depends(current_user), db: Session = Depends(get_db)):
    c = own_collection(db, user, cid)
    if body.name is not None:
        if not body.name.strip():
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Name can't be blank.")
        c.name = body.name.strip()
    if body.description is not None:
        c.description = body.description.strip()
    _commit_unique(db)
    return _summaries(db, [c])[0]


@router.delete("/{cid}", status_code=status.HTTP_204_NO_CONTENT)
def delete_collection(cid: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    c = own_collection(db, user, cid)
    db.delete(c)
    db.commit()


@router.post("/{cid}/items/{gid}", response_model=CollectionOut)
def add_item(cid: str, gid: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    c = own_collection(db, user, cid)
    g = own_generated(db, user, gid)
    if db.get(CollectionItem, (c.id, g.id)) is None:
        db.add(CollectionItem(collection_id=c.id, generated_question_id=g.id))
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
    return _summaries(db, [c])[0]


@router.delete("/{cid}/items/{gid}", response_model=CollectionOut)
def remove_item(cid: str, gid: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    c = own_collection(db, user, cid)
    item = db.get(CollectionItem, (c.id, parse_uuid(gid)))
    if item is not None:
        db.delete(item)
        db.commit()
    return _summaries(db, [c])[0]
