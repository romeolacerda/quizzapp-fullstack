"""Seed the database with demo users and AI-development quizzes.

Run from the project root::

    python -m scripts.seed

The script is idempotent: users are matched by email and quizzes by title, so
re-running it neither creates duplicates nor raises. It commits explicitly via
``SessionLocal`` and reports progress through the ``logging`` module.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import SessionLocal
from app.models.option import Option
from app.models.question import Question
from app.models.quiz import Quiz
from app.models.user import User

logger = logging.getLogger("scripts.seed")


@dataclass(frozen=True)
class UserSeed:
    """A user to create if one with the same email is missing."""

    email: str
    name: str


@dataclass(frozen=True)
class OptionSeed:
    """One answer option. Exactly one option per question is correct."""

    text: str
    is_correct: bool = False


@dataclass(frozen=True)
class QuestionSeed:
    """A question with its options and an explanation of the answer."""

    text: str
    explanation: str
    options: tuple[OptionSeed, ...]


@dataclass(frozen=True)
class QuizSeed:
    """A quiz to create if one with the same title is missing."""

    title: str
    description: str
    questions: tuple[QuestionSeed, ...] = field(default_factory=tuple)


USERS: tuple[UserSeed, ...] = (
    UserSeed(email="ada.lovelace@example.com", name="Ada Lovelace"),
    UserSeed(email="alan.turing@example.com", name="Alan Turing"),
    UserSeed(email="grace.hopper@example.com", name="Grace Hopper"),
)


QUIZ_FUNDAMENTALS = QuizSeed(
    title="AI Development Fundamentals",
    description="Core building blocks of modern LLM applications: tokens, embeddings, "
    "context windows, temperature, and retrieval.",
    questions=(
        QuestionSeed(
            text="What is a 'token' in the context of a large language model?",
            explanation="LLMs do not read raw characters or whole words; text is split into "
            "tokens (sub-word units) that the model processes and generates one at a time.",
            options=(
                OptionSeed(
                    text="A chunk of text, often a sub-word, that the model processes",
                    is_correct=True,
                ),
                OptionSeed(text="A unit of GPU memory reserved for inference"),
                OptionSeed(text="An API key used to authenticate requests"),
                OptionSeed(text="A single pixel in a generated image"),
            ),
        ),
        QuestionSeed(
            text="What does an embedding represent?",
            explanation="An embedding maps text (or other data) to a dense numeric vector so "
            "that semantically similar items land close together in vector space.",
            options=(
                OptionSeed(
                    text="A dense numeric vector capturing semantic meaning", is_correct=True
                ),
                OptionSeed(text="A compressed copy of the original training corpus"),
                OptionSeed(text="The random seed used to initialize model weights"),
                OptionSeed(text="A cache of the model's most recent responses"),
            ),
        ),
        QuestionSeed(
            text="What is the 'context window' of a language model?",
            explanation="The context window is the maximum number of tokens (prompt plus "
            "generated output) the model can attend to at once; content beyond it is lost.",
            options=(
                OptionSeed(
                    text="The maximum number of tokens the model can consider at once",
                    is_correct=True,
                ),
                OptionSeed(text="The time limit before an API request times out"),
                OptionSeed(text="The user interface panel that displays the chat"),
                OptionSeed(text="The number of GPUs allocated to a single request"),
            ),
        ),
        QuestionSeed(
            text="In sampling, what does a higher 'temperature' value generally do?",
            explanation="Temperature scales the probability distribution over next tokens. "
            "Higher values flatten it, producing more random and varied output; lower values "
            "make the model more deterministic.",
            options=(
                OptionSeed(text="Makes the output more random and varied", is_correct=True),
                OptionSeed(text="Makes the output strictly deterministic"),
                OptionSeed(text="Increases the size of the context window"),
                OptionSeed(text="Speeds up token generation on the GPU"),
            ),
        ),
        QuestionSeed(
            text="What is the main purpose of a vector database in an AI application?",
            explanation="Vector databases index embeddings and support fast nearest-neighbor "
            "search, which powers semantic retrieval such as the 'R' in RAG.",
            options=(
                OptionSeed(
                    text="To store embeddings and run similarity search over them", is_correct=True
                ),
                OptionSeed(text="To fine-tune the model's weights on new data"),
                OptionSeed(text="To host the model and serve inference requests"),
                OptionSeed(text="To translate prompts between human languages"),
            ),
        ),
    ),
)


QUIZ_ADVANCED = QuizSeed(
    title="AI Development: RAG, Prompting & Agents",
    description="Applied LLM engineering: retrieval-augmented generation, prompt engineering, "
    "fine-tuning, hallucination, agents, and function calling.",
    questions=(
        QuestionSeed(
            text="What problem does Retrieval-Augmented Generation (RAG) primarily address?",
            explanation="RAG injects relevant external documents into the prompt so the model "
            "can answer using current or private knowledge it was never trained on, reducing "
            "reliance on memorized facts.",
            options=(
                OptionSeed(
                    text="Grounding answers in external, up-to-date knowledge", is_correct=True
                ),
                OptionSeed(text="Making the model respond faster"),
                OptionSeed(text="Reducing the number of parameters in the model"),
                OptionSeed(text="Encrypting the prompt before sending it"),
            ),
        ),
        QuestionSeed(
            text="What is a 'hallucination' in the output of a language model?",
            explanation="A hallucination is confident but false or fabricated content. The "
            "model generates plausible-sounding text that is not grounded in fact or context.",
            options=(
                OptionSeed(
                    text="Confident output that is factually wrong or fabricated", is_correct=True
                ),
                OptionSeed(text="A deliberate refusal to answer a question"),
                OptionSeed(text="An error returned when the API is overloaded"),
                OptionSeed(text="A duplicate response caused by a retry"),
            ),
        ),
        QuestionSeed(
            text="What does 'prompt engineering' refer to?",
            explanation="Prompt engineering is the practice of crafting inputs (instructions, "
            "examples, formatting, constraints) to steer a model toward better outputs without "
            "changing its weights.",
            options=(
                OptionSeed(
                    text="Designing inputs that steer the model toward better outputs",
                    is_correct=True,
                ),
                OptionSeed(text="Retraining the model from scratch on new data"),
                OptionSeed(text="Compiling the model into optimized GPU kernels"),
                OptionSeed(text="Writing the backend code that calls the API"),
            ),
        ),
        QuestionSeed(
            text="How does fine-tuning differ from prompting?",
            explanation="Fine-tuning updates the model's weights by training on examples, "
            "producing lasting behavior changes, whereas prompting only shapes behavior at "
            "inference time without altering weights.",
            options=(
                OptionSeed(
                    text="Fine-tuning updates the model's weights; prompting does not",
                    is_correct=True,
                ),
                OptionSeed(text="Fine-tuning only works at inference time"),
                OptionSeed(text="Prompting permanently changes the model's parameters"),
                OptionSeed(text="They are two names for the exact same technique"),
            ),
        ),
        QuestionSeed(
            text="What does 'function calling' (tool use) let a language model do?",
            explanation="Function calling lets the model emit a structured request to invoke a "
            "developer-defined tool or API, so it can take actions or fetch data instead of "
            "only returning free-form text.",
            options=(
                OptionSeed(
                    text="Request structured calls to developer-defined tools or APIs",
                    is_correct=True,
                ),
                OptionSeed(text="Execute arbitrary shell commands on the GPU host"),
                OptionSeed(text="Rewrite its own training objective during inference"),
                OptionSeed(text="Compress the context window into fewer tokens"),
            ),
        ),
        QuestionSeed(
            text="In AI systems, what best describes an 'agent'?",
            explanation="An agent uses an LLM to reason, plan, and call tools in a loop to "
            "accomplish a goal, deciding its next step from the results of previous actions "
            "rather than producing a single reply.",
            options=(
                OptionSeed(
                    text="A system that reasons and calls tools in a loop to reach a goal",
                    is_correct=True,
                ),
                OptionSeed(text="A single prompt-and-response with no tool use"),
                OptionSeed(text="A hardware accelerator dedicated to inference"),
                OptionSeed(text="A fixed dataset used to evaluate the model"),
            ),
        ),
        QuestionSeed(
            text="Why is 'chunking' used when building a RAG knowledge base?",
            explanation="Documents are split into smaller chunks so each embedding captures a "
            "focused passage and retrieval returns relevant, appropriately sized context that "
            "fits the model's window.",
            options=(
                OptionSeed(
                    text="To split documents into retrievable, appropriately sized passages",
                    is_correct=True,
                ),
                OptionSeed(text="To permanently delete sensitive data from documents"),
                OptionSeed(text="To increase the model's parameter count"),
                OptionSeed(text="To translate documents into vector format for training"),
            ),
        ),
        QuestionSeed(
            text="What similarity metric is most commonly used to compare embeddings?",
            explanation="Cosine similarity measures the angle between two vectors, ignoring "
            "magnitude, which makes it a standard choice for comparing semantic embeddings.",
            options=(
                OptionSeed(text="Cosine similarity", is_correct=True),
                OptionSeed(text="Mean squared error of raw token ids"),
                OptionSeed(text="The BLEU score between the two texts"),
                OptionSeed(text="The edit (Levenshtein) distance of the source strings"),
            ),
        ),
    ),
)


QUIZZES: tuple[QuizSeed, ...] = (QUIZ_FUNDAMENTALS, QUIZ_ADVANCED)


def _validate_quiz(quiz: QuizSeed) -> None:
    """Fail fast if a quiz violates the one-correct-option invariant.

    The database enforces at most one correct option via the
    ``uq_one_correct_option`` partial unique index; seeding also requires
    exactly one so every question is answerable.
    """
    for question in quiz.questions:
        correct = [option for option in question.options if option.is_correct]
        if len(correct) != 1:
            raise ValueError(
                f"Quiz {quiz.title!r} question {question.text!r} has "
                f"{len(correct)} correct options; exactly one is required."
            )


def seed_users(session: Session, users: tuple[UserSeed, ...]) -> int:
    """Insert each user whose email is not already present. Return count created."""
    existing_emails = set(session.scalars(select(User.email)).all())
    created = 0
    for seed in users:
        if seed.email in existing_emails:
            logger.info("User %s already exists; skipping", seed.email)
            continue
        session.add(User(email=seed.email, name=seed.name))
        created += 1
        logger.info("Created user %s", seed.email)
    return created


def _build_quiz(seed: QuizSeed) -> Quiz:
    """Construct a fully populated ``Quiz`` ORM graph from seed data."""
    quiz = Quiz(title=seed.title, description=seed.description)
    for q_index, question_seed in enumerate(seed.questions):
        question = Question(
            text=question_seed.text,
            explanation=question_seed.explanation,
            position=q_index,
        )
        for o_index, option_seed in enumerate(question_seed.options):
            question.options.append(
                Option(
                    text=option_seed.text,
                    is_correct=option_seed.is_correct,
                    position=o_index,
                )
            )
        quiz.questions.append(question)
    return quiz


def seed_quizzes(session: Session, quizzes: tuple[QuizSeed, ...]) -> int:
    """Insert each quiz whose title is not already present. Return count created."""
    existing_titles = set(session.scalars(select(Quiz.title)).all())
    created = 0
    for seed in quizzes:
        if seed.title in existing_titles:
            logger.info("Quiz %r already exists; skipping", seed.title)
            continue
        _validate_quiz(seed)
        session.add(_build_quiz(seed))
        created += 1
        logger.info("Created quiz %r with %d questions", seed.title, len(seed.questions))
    return created


def main() -> None:
    """Seed users and quizzes within a single committed transaction."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    for quiz in QUIZZES:
        _validate_quiz(quiz)

    session = SessionLocal()
    try:
        users_created = seed_users(session, USERS)
        quizzes_created = seed_quizzes(session, QUIZZES)
        session.commit()
        logger.info(
            "Seed complete: %d users created, %d quizzes created",
            users_created,
            quizzes_created,
        )
    except Exception:
        session.rollback()
        logger.exception("Seeding failed; rolled back")
        raise
    finally:
        session.close()


if __name__ == "__main__":
    main()
