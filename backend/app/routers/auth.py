from pydantic import BaseModel
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..config import get_settings
from ..db import get_db
from ..deps import RateLimiter, current_user
from ..models import User
from ..schemas import LoginIn, RegisterIn, UserOut
from ..security import create_access_token, hash_password, verify_password

router = APIRouter(prefix="/auth", tags=["auth"])
login_limiter = RateLimiter()


def _set_session(response: Response, user: User) -> None:
    s = get_settings()
    response.set_cookie(
        s.cookie_name,
        create_access_token(user.id),
        max_age=s.jwt_expire_minutes * 60,
        httponly=True,
        secure=s.cookie_secure,
        samesite="lax",
        path="/",
    )


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(body: RegisterIn, response: Response, request: Request, db: Session = Depends(get_db)):
    login_limiter.check(f"register:{request.client.host if request.client else '-'}", 20, 3600)
    email = body.email.lower()
    if db.scalar(select(User.id).where(User.email == email)):
        raise HTTPException(status.HTTP_409_CONFLICT, "An account with this email already exists. Log in instead.")
    user = User(email=email, name=body.name, password_hash=hash_password(body.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "An account with this email already exists. Log in instead.")
    _set_session(response, user)
    return user


@router.post("/login", response_model=UserOut)
def login(body: LoginIn, response: Response, request: Request, db: Session = Depends(get_db)):
    email = body.email.lower()
    login_limiter.check(f"login:{email}", 10, 900)
    user = db.scalar(select(User).where(User.email == email))
    if not verify_password(user.password_hash if user else None, body.password):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Email or password is incorrect.")
    _set_session(response, user)
    return user


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(response: Response):
    s = get_settings()
    response.delete_cookie(s.cookie_name, path="/", httponly=True, secure=s.cookie_secure, samesite="lax")


class SessionOut(BaseModel):
    user: UserOut | None


@router.get("/session", response_model=SessionOut)
def session(request: Request, db: Session = Depends(get_db)):
    """Who is logged in, or null. Unlike /me this never returns 401, so the app can check quietly."""
    try:
        return SessionOut(user=current_user(request, db))
    except HTTPException:
        return SessionOut(user=None)


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(current_user)):
    return user
