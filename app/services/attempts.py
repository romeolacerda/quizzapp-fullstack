"""Attempt lifecycle services and the result DTO builder."""

from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.errors import ConflictError, NotFoundError, ValidationError
from app.models.attempt import Attempt
from app.models.attempt_answer import AttemptAnswer
from app.models.notification import Notification
from app.models.option import Option
from app.models.question import Question
from app.models.quiz import Quiz
from app.models.user import User
from app.schemas import AttemptDetailOut, AttemptQuestionOut, OptionPublicOut
from app.services.scoring import motivation_message, percentage


def start_attempt(db: Session, quiz_id: int, user_id: int) -> Attempt:
    if db.get(Quiz, quiz_id) is None:
        raise NotFoundError("quiz not found")
    if db.get(User, user_id) is None:
        raise NotFoundError("user not found")
    existing = db.execute(
        select(Attempt).where(
            Attempt.user_id == user_id,
            Attempt.quiz_id == quiz_id,
            Attempt.status == "in_progress",
        )
    ).scalar_one_or_none()
    if existing is not None:
        raise ConflictError("an attempt for this quiz is already in progress")
    total = db.execute(
        select(func.count(Question.id)).where(Question.quiz_id == quiz_id)
    ).scalar_one()
    if total == 0:
        raise ValidationError("quiz has no questions")
    attempt = Attempt(
        user_id=user_id,
        quiz_id=quiz_id,
        status="in_progress",
        total_questions=total,
        started_at=datetime.now(UTC),
    )
    db.add(attempt)
    db.commit()
    db.refresh(attempt)
    return attempt


def get_attempt(db: Session, quiz_id: int, attempt_id: int) -> Attempt:
    attempt = db.get(Attempt, attempt_id)
    if attempt is None or attempt.quiz_id != quiz_id:
        raise NotFoundError("attempt not found")
    return attempt


def save_answer(
    db: Session, quiz_id: int, attempt_id: int, question_id: int, option_id: int
) -> Attempt:
    attempt = get_attempt(db, quiz_id, attempt_id)
    if attempt.status != "in_progress":
        raise ConflictError("attempt already submitted")
    question = db.get(Question, question_id)
    if question is None or question.quiz_id != quiz_id:
        raise ValidationError("question does not belong to this quiz")
    option = db.get(Option, option_id)
    if option is None or option.question_id != question_id:
        raise ValidationError("option does not belong to this question")
    existing = db.execute(
        select(AttemptAnswer).where(
            AttemptAnswer.attempt_id == attempt_id,
            AttemptAnswer.question_id == question_id,
        )
    ).scalar_one_or_none()
    if existing is None:
        db.add(
            AttemptAnswer(
                attempt_id=attempt_id,
                question_id=question_id,
                selected_option_id=option_id,
            )
        )
    else:
        existing.selected_option_id = option_id
    db.commit()
    db.refresh(attempt)
    return attempt


def submit_attempt(db: Session, quiz_id: int, attempt_id: int) -> Attempt:
    attempt = get_attempt(db, quiz_id, attempt_id)
    if attempt.status != "in_progress":
        raise ConflictError("attempt already submitted")
    answers = (
        db.execute(select(AttemptAnswer).where(AttemptAnswer.attempt_id == attempt_id))
        .scalars()
        .all()
    )
    if len(answers) != attempt.total_questions:
        raise ValidationError("all questions must be answered before submitting")
    score = 0
    for ans in answers:
        option = db.get(Option, ans.selected_option_id)
        ans.is_correct = bool(option.is_correct)
        if ans.is_correct:
            score += 1
    attempt.score = score
    attempt.status = "submitted"
    attempt.submitted_at = datetime.now(UTC)
    # Outbox write: committed atomically with the state change above.
    user = db.get(User, attempt.user_id)
    db.add(
        Notification(
            attempt_id=attempt.id,
            to_email=user.email,
            type="attempt_result",
            status="pending",
        )
    )
    db.commit()
    db.refresh(attempt)
    return attempt


def list_attempts(db: Session, user_id: int) -> list[Attempt]:
    return list(
        db.execute(
            select(Attempt).where(Attempt.user_id == user_id).order_by(Attempt.id.desc())
        ).scalars()
    )


def build_attempt_detail(db: Session, attempt: Attempt) -> AttemptDetailOut:
    questions = (
        db.execute(
            select(Question).where(Question.quiz_id == attempt.quiz_id).order_by(Question.position)
        )
        .scalars()
        .all()
    )
    answers = {a.question_id: a for a in attempt.answers}
    submitted = attempt.status == "submitted"
    items: list[AttemptQuestionOut] = []
    for q in questions:
        ans = answers.get(q.id)
        item = AttemptQuestionOut(
            question_id=q.id,
            text=q.text,
            options=[OptionPublicOut(id=o.id, text=o.text) for o in q.options],
            selected_option_id=ans.selected_option_id if ans else None,
        )
        if submitted:
            item.is_correct = ans.is_correct if ans else None
            item.correct_option_id = next((o.id for o in q.options if o.is_correct), None)
            item.explanation = q.explanation
        items.append(item)
    graded = submitted and attempt.score is not None
    return AttemptDetailOut(
        id=attempt.id,
        quiz_id=attempt.quiz_id,
        user_id=attempt.user_id,
        status=attempt.status,
        total_questions=attempt.total_questions,
        score=attempt.score,
        score_percentage=percentage(attempt.score, attempt.total_questions) if graded else None,
        motivation=motivation_message(attempt.score, attempt.total_questions) if graded else None,
        started_at=attempt.started_at,
        submitted_at=attempt.submitted_at,
        questions=items,
    )
