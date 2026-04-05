"""FinGuard FastAPI application entrypoint."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import OperationalError

from app.api import auth_routes, dashboard_routes, record_routes, user_routes
from app.core.config import get_settings
from app.core.http_errors import MSG_DB_UNAVAILABLE, MSG_INTERNAL_ERROR
from app.db.base import Base
from app.db.session import engine
from app.models import FinancialRecord, User  # noqa: F401 — register ORM mappers
from app.services.record_service import InvalidRecordScopeError

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("finguard")


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    try:
        Base.metadata.create_all(bind=engine)
        if engine.dialect.name == "postgresql":
            with engine.begin() as conn:
                conn.execute(
                    text(
                        "ALTER TABLE financial_records ADD COLUMN IF NOT EXISTS "
                        "is_deleted BOOLEAN NOT NULL DEFAULT false"
                    )
                )
                conn.execute(
                    text(
                        "CREATE INDEX IF NOT EXISTS ix_financial_records_is_deleted "
                        "ON financial_records (is_deleted)"
                    )
                )
        logger.info("ORM metadata synchronized (create_all).")
    except OperationalError as exc:
        logger.error(
            "Database unreachable at startup: %s. "
            "Check DB_* in .env (pooler host if IPv4 needed). "
            "Or set ALLOW_START_WITHOUT_DB=true to boot without create_all.",
            exc,
        )
        if not settings.ALLOW_START_WITHOUT_DB:
            raise
        logger.warning(
            "Continuing without database sync; DB-dependent routes will fail.",
        )
    yield


app = FastAPI(title="FinGuard", version="1.0.0", lifespan=lifespan)

app.include_router(auth_routes.router)
app.include_router(user_routes.router)
app.include_router(record_routes.router)
app.include_router(dashboard_routes.router)


@app.exception_handler(OperationalError)
async def database_unavailable_handler(
    _request: Request,
    exc: OperationalError,
) -> JSONResponse:
    logger.warning("Database operational error: %s", exc)
    return JSONResponse(
        status_code=503,
        content={"detail": MSG_DB_UNAVAILABLE},
    )


@app.exception_handler(InvalidRecordScopeError)
async def record_scope_forbidden_handler(
    _request: Request,
    exc: InvalidRecordScopeError,
) -> JSONResponse:
    return JSONResponse(
        status_code=403,
        content={"detail": str(exc)},
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(
    _request: Request, exc: Exception
) -> JSONResponse:
    logger.error(
        "Unhandled error",
        exc_info=(type(exc), exc, exc.__traceback__),
    )
    return JSONResponse(
        status_code=500,
        content={"detail": MSG_INTERNAL_ERROR},
    )


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
