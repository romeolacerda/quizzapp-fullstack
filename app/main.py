"""FastAPI application entrypoint."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api import attempts_router, history_router, quizzes_router, users_router
from app.config import settings
from app.db import SessionLocal
from app.errors import register_exception_handlers
from app.services.notifications import dispatch_pending_notifications

logging.basicConfig(level=settings.log_level)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Fault tolerance: flush any notifications left pending by a prior crash.
    try:
        dispatch_pending_notifications(app.state.session_factory)
    except Exception:
        logger.exception("startup outbox sweep failed")
    yield


def create_app() -> FastAPI:
    app = FastAPI(title="Quiz App", lifespan=lifespan)
    app.state.session_factory = SessionLocal
    register_exception_handlers(app)
    app.include_router(users_router, prefix="/users", tags=["users"])
    app.include_router(quizzes_router, prefix="/quizzes", tags=["quizzes"])
    app.include_router(attempts_router, prefix="/quizzes/{quiz_id}/attempts", tags=["attempts"])
    app.include_router(history_router, prefix="/attempts", tags=["attempts"])
    return app


app = create_app()
