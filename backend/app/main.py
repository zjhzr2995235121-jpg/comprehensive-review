import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api.router import api_router
from app.db.session import connect_db, ensure_schema

logger = logging.getLogger("app.validation")


@asynccontextmanager
async def lifespan(app: FastAPI):
    conn = connect_db()
    try:
        ensure_schema(conn)
    finally:
        conn.close()
    yield


app = FastAPI(title="Geo Science Comprehensive Evaluation Platform", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """把 422 错误的详细字段信息打印到日志，便于排查前端到底传了什么不合法的数据。"""
    errors = exc.errors()
    logger.warning(
        "422 validation failed: %s %s -> %s",
        request.method,
        request.url.path,
        errors,
    )
    return JSONResponse(status_code=422, content={"detail": errors})


@app.get("/health")
def health():
    return {"status": "ok"}


app.include_router(api_router)

# Serve uploaded proof files.
uploads_dir = Path(__file__).resolve().parent.parent / "uploads"
uploads_dir.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=str(uploads_dir)), name="uploads")
