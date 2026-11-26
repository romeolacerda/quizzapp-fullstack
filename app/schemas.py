"""Pydantic v2 request/response schemas. Input and output kept separate."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator


# ---- Users ----
class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    name: str | None
    created_at: datetime


# ---- Quiz input ----
class OptionCreate(BaseModel):
    text: str = Field(min_length=1)
    is_correct: bool = False


class QuestionCreate(BaseModel):
    text: str = Field(min_length=1)
    explanation: str | None = None
    options: list[OptionCreate] = Field(min_length=2)

    @model_validator(mode="after")
    def exactly_one_correct(self) -> QuestionCreate:
        if sum(1 for o in self.options if o.is_correct) != 1:
            raise ValueError("each question must have exactly one correct option")
        return self


class QuizCreate(BaseModel):
    title: str = Field(min_length=1)
    description: str | None = None
    questions: list[QuestionCreate] = Field(min_length=1)


# ---- Quiz output (correctness + explanation hidden) ----
class OptionPublicOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    text: str


class QuestionPublicOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    text: str
    options: list[OptionPublicOut]


class QuizSummaryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str | None
    created_at: datetime


class QuizDetailOut(QuizSummaryOut):
    questions: list[QuestionPublicOut]


# ---- Attempts ----
class AttemptStartIn(BaseModel):
    user_id: int


class AnswerIn(BaseModel):
    question_id: int
    option_id: int


class AttemptQuestionOut(BaseModel):
    question_id: int
    text: str
    options: list[OptionPublicOut]
    selected_option_id: int | None = None
    # Populated only after submission; stays null while in progress.
    is_correct: bool | None = None
    correct_option_id: int | None = None
    explanation: str | None = None


class AttemptDetailOut(BaseModel):
    id: int
    quiz_id: int
    user_id: int
    status: str
    total_questions: int
    score: int | None = None
    score_percentage: int | None = None
    motivation: str | None = None
    started_at: datetime
    submitted_at: datetime | None = None
    questions: list[AttemptQuestionOut]


class AttemptSummaryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    quiz_id: int
    status: str
    score: int | None
    total_questions: int
    started_at: datetime
    submitted_at: datetime | None
