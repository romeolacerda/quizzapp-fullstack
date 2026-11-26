"""HTTP routers (thin): users, quizzes, attempts, and attempt history."""

from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, Query, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models.user import User
from app.schemas import (
    AnswerIn,
    AttemptDetailOut,
    AttemptStartIn,
    AttemptSummaryOut,
    QuizCreate,
    QuizDetailOut,
    QuizSummaryOut,
    UserOut,
)
from app.services import attempts as attempt_service
from app.services import quizzes as quiz_service
from app.services.notifications import dispatch_pending_notifications

DbDep = Annotated[Session, Depends(get_db)]

users_router = APIRouter()
quizzes_router = APIRouter()
attempts_router = APIRouter()
history_router = APIRouter()


@users_router.get("", response_model=list[UserOut])
def list_users(db: DbDep) -> list[User]:
    return list(db.execute(select(User).order_by(User.id)).scalars())


@quizzes_router.get("", response_model=list[QuizSummaryOut])
def list_quizzes(db: DbDep):
    return quiz_service.list_quizzes(db)


@quizzes_router.post("", response_model=QuizDetailOut, status_code=status.HTTP_201_CREATED)
def create_quiz(payload: QuizCreate, db: DbDep):
    return quiz_service.create_quiz(db, payload)


@quizzes_router.get("/{quiz_id}", response_model=QuizDetailOut)
def get_quiz(quiz_id: int, db: DbDep):
    return quiz_service.get_quiz(db, quiz_id)


@attempts_router.post("", response_model=AttemptDetailOut, status_code=status.HTTP_201_CREATED)
def start_attempt(quiz_id: int, payload: AttemptStartIn, db: DbDep):
    attempt = attempt_service.start_attempt(db, quiz_id, payload.user_id)
    return attempt_service.build_attempt_detail(db, attempt)


@attempts_router.get("/{attempt_id}", response_model=AttemptDetailOut)
def get_attempt(quiz_id: int, attempt_id: int, db: DbDep):
    attempt = attempt_service.get_attempt(db, quiz_id, attempt_id)
    return attempt_service.build_attempt_detail(db, attempt)


@attempts_router.post("/{attempt_id}/answers", response_model=AttemptDetailOut)
def save_answer(quiz_id: int, attempt_id: int, payload: AnswerIn, db: DbDep):
    attempt = attempt_service.save_answer(
        db, quiz_id, attempt_id, payload.question_id, payload.option_id
    )
    return attempt_service.build_attempt_detail(db, attempt)


@attempts_router.post("/{attempt_id}/submit", response_model=AttemptDetailOut)
def submit_attempt(
    quiz_id: int,
    attempt_id: int,
    request: Request,
    background_tasks: BackgroundTasks,
    db: DbDep,
):
    attempt = attempt_service.submit_attempt(db, quiz_id, attempt_id)
    background_tasks.add_task(dispatch_pending_notifications, request.app.state.session_factory)
    return attempt_service.build_attempt_detail(db, attempt)


@history_router.get("", response_model=list[AttemptSummaryOut])
def list_attempts(user_id: Annotated[int, Query()], db: DbDep):
    return attempt_service.list_attempts(db, user_id)
