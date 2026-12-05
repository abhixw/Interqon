import re
import uuid

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..config import get_settings
from ..db import get_db
from ..deps import current_user, llm_rate_limit, llm_rate_limiter, parse_uuid
from ..models import GeneratedQuestion, GenerationRun, Resume, User
from ..schemas import GeneratedOut, GenerateIn, ResumeDetail, ResumeSummary, RunOut
from ..services import tech_catalog
from ..services.llm import LLMClient, LLMError, LLMNotConfigured, get_llm, optional_llm
from ..services.pdf import PdfError, extract_text
from ..services.question_generator import generate
from ..services.resume_analyzer import analyze
from .common import generated_out, resume_summaries

router = APIRouter(prefix="/resumes", tags=["resumes"])


class GenerateOut(BaseModel):
    run: RunOut
    questions: list[GeneratedOut]


def own_resume(db: Session, user: User, resume_id: str) -> Resume:
    r = db.get(Resume, parse_uuid(resume_id))
    if r is None or r.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Resume not found.")
    return r


def _detail(db: Session, r: Resume) -> ResumeDetail:
    summary = resume_summaries(db, [r])[0]
    run_counts = dict(
        db.execute(
            select(GeneratedQuestion.run_id, func.count()).where(GeneratedQuestion.resume_id == r.id).group_by(GeneratedQuestion.run_id)
        ).all()
    )
    runs = db.scalars(select(GenerationRun).where(GenerationRun.resume_id == r.id).order_by(GenerationRun.created_at.desc())).all()
    return ResumeDetail(
        **summary.model_dump(),
        analysis=r.analysis or {},
        error=r.error,
        text=r.text,
        runs=[RunOut(id=x.id, created_at=x.created_at, model=x.model, params=x.params, question_count=run_counts.get(x.id, 0)) for x in runs],
        llm_configured=get_settings().llm_configured,
    )


def _safe_filename(name: str) -> str:
    name = re.sub(r"[^\w.\- ()]+", "_", name.rsplit("/", 1)[-1].rsplit("\\", 1)[-1]).strip() or "resume.pdf"
    return name[:200]


def _analyse(db: Session, r: Resume, user: User, llm: LLMClient) -> None:
    llm_rate_limiter.check(f"llm:{user.id}", get_settings().llm_rate_limit_per_hour)
    r.analysis = analyze(r.text, llm)
    r.status, r.error = "analyzed", ""
    db.commit()


@router.get("", response_model=list[ResumeSummary])
def list_resumes(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(Resume).where(Resume.user_id == user.id).order_by(Resume.created_at.desc())).all()
    return resume_summaries(db, list(rows))


@router.post("", response_model=ResumeDetail, status_code=status.HTTP_201_CREATED)
def upload_resume(
    file: UploadFile = File(...),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    llm: LLMClient | None = Depends(optional_llm),
):
    s = get_settings()
    if not (file.filename or "").lower().endswith(".pdf"):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Upload your resume as a .pdf file.")
    limit = int(s.max_resume_mb * 1024 * 1024)
    data = file.file.read(limit + 1)
    if len(data) > limit:
        raise HTTPException(413, f"The file is larger than {s.max_resume_mb:g} MB.")
    size = len(data)
    try:
        text, pages = extract_text(data, max_pages=s.max_resume_pages, max_chars=s.max_resume_chars)
    except PdfError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc))
    finally:
        del data  # the PDF itself is never stored

    r = Resume(
        user_id=user.id,
        filename=_safe_filename(file.filename or "resume.pdf"),
        size_bytes=size,
        page_count=pages,
        text=text,
        analysis={"skills": tech_catalog.detect(text)},
        status="uploaded",
    )
    db.add(r)
    db.commit()

    # Text and detected technologies are saved even if the AI step fails; the user can retry analysis.
    try:
        if llm is None:
            raise LLMNotConfigured(
                "Text and technologies were extracted, but AI analysis isn't set up on this server "
                "(LLM_API_KEY is missing), so projects and experience weren't analysed."
            )
        _analyse(db, r, user, llm)
    except (LLMError, HTTPException) as exc:
        db.rollback()
        r = db.get(Resume, r.id)
        r.error = exc.detail if isinstance(exc, HTTPException) else str(exc)
        db.commit()
    return _detail(db, r)


@router.get("/{resume_id}", response_model=ResumeDetail)
def get_resume(resume_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return _detail(db, own_resume(db, user, resume_id))


@router.delete("/{resume_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_resume(resume_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    r = own_resume(db, user, resume_id)
    db.delete(r)
    db.commit()


@router.post("/{resume_id}/analyze", response_model=ResumeDetail)
def reanalyse(resume_id: str, user: User = Depends(current_user), db: Session = Depends(get_db), llm: LLMClient = Depends(get_llm)):
    r = own_resume(db, user, resume_id)
    _analyse(db, r, user, llm)
    return _detail(db, r)


@router.post("/{resume_id}/generate", response_model=GenerateOut, status_code=status.HTTP_201_CREATED)
def generate_questions(
    resume_id: str,
    body: GenerateIn,
    user: User = Depends(llm_rate_limit),
    db: Session = Depends(get_db),
    llm: LLMClient = Depends(get_llm),
):
    r = own_resume(db, user, resume_id)
    if r.status != "analyzed":
        raise HTTPException(status.HTTP_409_CONFLICT, "Analyse the resume before generating questions.")
    previous = db.scalars(
        select(GeneratedQuestion.question)
        .where(GeneratedQuestion.resume_id == r.id)
        .order_by(GeneratedQuestion.created_at.desc())
        .limit(40)
    ).all()
    items = generate(
        text=r.text,
        analysis=r.analysis,
        categories=list(dict.fromkeys(body.categories)),
        difficulties=list(dict.fromkeys(body.difficulties)),
        count=body.count,
        focus=body.focus,
        llm=llm,
        avoid=list(previous),
    )
    run = GenerationRun(id=uuid.uuid4(), resume_id=r.id, user_id=user.id, model=getattr(llm, "model", ""), params=body.model_dump())
    db.add(run)
    db.flush()  # the run row must exist before questions reference it
    rows = [GeneratedQuestion(user_id=user.id, resume_id=r.id, run_id=run.id, position=i, **item) for i, item in enumerate(items)]
    db.add_all(rows)
    db.commit()
    return GenerateOut(
        run=RunOut(id=run.id, created_at=run.created_at, model=run.model, params=run.params, question_count=len(rows)),
        questions=generated_out(db, user.id, rows),
    )


@router.get("/{resume_id}/questions", response_model=list[GeneratedOut])
def resume_questions(
    resume_id: str,
    run_id: str | None = None,
    category: str | None = None,
    difficulty: str | None = None,
    grounding: str | None = None,
    completed: bool | None = None,
    bookmarked: bool | None = None,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    r = own_resume(db, user, resume_id)
    from .generated import query_generated  # local import avoids a cycle

    return query_generated(
        db, user, resume_id=r.id, run_id=parse_uuid(run_id) if run_id else None, category=category,
        difficulty=difficulty, grounding=grounding, completed=completed, bookmarked=bookmarked,
    )
