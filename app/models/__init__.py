"""ORM models. Importing this package registers every table on ``Base.metadata``."""

from app.models.attempt import Attempt
from app.models.attempt_answer import AttemptAnswer
from app.models.notification import Notification
from app.models.option import Option
from app.models.question import Question
from app.models.quiz import Quiz
from app.models.user import User

__all__ = [
    "Attempt",
    "AttemptAnswer",
    "Notification",
    "Option",
    "Question",
    "Quiz",
    "User",
]
