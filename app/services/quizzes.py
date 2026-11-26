"""Quiz read/write services."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.errors import NotFoundError
from app.models.option import Option
from app.models.question import Question
from app.models.quiz import Quiz
from app.schemas import QuizCreate


def list_quizzes(db: Session) -> list[Quiz]:
    return list(db.execute(select(Quiz).order_by(Quiz.id)).scalars())


def get_quiz(db: Session, quiz_id: int) -> Quiz:
    quiz = db.get(Quiz, quiz_id)
    if quiz is None:
        raise NotFoundError("quiz not found")
    return quiz


def create_quiz(db: Session, payload: QuizCreate) -> Quiz:
    quiz = Quiz(title=payload.title, description=payload.description)
    for q_index, q in enumerate(payload.questions):
        question = Question(text=q.text, explanation=q.explanation, position=q_index)
        for o_index, opt in enumerate(q.options):
            question.options.append(
                Option(text=opt.text, is_correct=opt.is_correct, position=o_index)
            )
        quiz.questions.append(question)
    db.add(quiz)
    db.commit()
    db.refresh(quiz)
    return quiz
