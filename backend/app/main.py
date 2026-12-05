import logging

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from .config import get_settings
from .db import SessionLocal
from .routers import auth, bookmarks, collections, dashboard, generated, progress, resumes, search, subjects
from .services.llm import LLMError

logging.basicConfig(level=logging.INFO)
settings = get_settings()

app = FastAPI(
    title="PrepTrack API",
    version="1.0.0",
    docs_url="/api/docs" if settings.app_env != "production" else None,
    openapi_url="/api/openapi.json" if settings.app_env != "production" else None,
)

if settings.cors_origins:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Content-Type", "X-Requested-With", "Authorization"],
    )

UNSAFE = {"POST", "PUT", "PATCH", "DELETE"}


@app.middleware("http")
async def csrf_and_headers(request: Request, call_next):
    # Cookie-authenticated writes must carry a header that cross-site forms can't send.
    if (
        request.method in UNSAFE
        and request.url.path.startswith("/api/")
        and request.headers.get("x-requested-with") != "XMLHttpRequest"
        and not request.headers.get("authorization", "").lower().startswith("bearer ")
    ):
        return JSONResponse({"detail": "Missing X-Requested-With header."}, status_code=403)
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("Referrer-Policy", "same-origin")
    response.headers.setdefault("X-Frame-Options", "DENY")
    if request.url.path.startswith("/api/"):
        response.headers.setdefault("Cache-Control", "no-store")
    return response


@app.exception_handler(LLMError)
async def llm_error_handler(_: Request, exc: LLMError):
    return JSONResponse({"detail": str(exc)}, status_code=exc.status_code)


@app.exception_handler(RequestValidationError)
async def validation_handler(_: Request, exc: RequestValidationError):
    # One readable message plus the field errors for forms.
    errors = [
        {"field": ".".join(str(p) for p in e.get("loc", [])[1:]), "message": e.get("msg", "").removeprefix("Value error, ")}
        for e in exc.errors()
    ]
    first = errors[0] if errors else {"field": "", "message": "Invalid request."}
    label = first["field"].replace("_", " ")
    return JSONResponse({"detail": f"{label}: {first['message']}" if label else first["message"], "errors": errors}, status_code=422)


for r in (auth, subjects, progress, bookmarks, dashboard, search, resumes, generated, collections):
    app.include_router(r.router, prefix="/api")


@app.get("/api/health", tags=["health"])
def health():
    try:
        with SessionLocal() as db:
            db.execute(text("select 1"))
        db_ok = True
    except Exception:
        db_ok = False
    body = {"status": "ok" if db_ok else "degraded", "database": db_ok, "llm_configured": settings.llm_configured}
    if not db_ok:
        raise HTTPException(503, body)
    return body
