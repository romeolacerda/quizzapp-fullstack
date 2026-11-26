# Quiz App

A small but functional quiz API: users pick a quiz, start an attempt, answer questions, and
submit to get a score with per-question correctness, explanations, and a motivation message.
Submitting asynchronously triggers a (mocked) results email via an outbox. Users can view their
attempt history and retake quizzes — each attempt is preserved.

No auth/passwords — the acting user is passed explicitly (kept intentionally simple).

## Stack

FastAPI · SQLAlchemy 2.0 (sync, psycopg3) · Alembic · Pydantic v2 · PostgreSQL 17 · pytest · ruff.

## Setup

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env            # defaults match docker-compose

docker compose up -d            # start PostgreSQL (main + test databases)
alembic upgrade head            # create the schema
python -m scripts.seed          # seed users + two AI-development quizzes (idempotent)
```

## Run

```bash
uvicorn app.main:app --reload   # http://127.0.0.1:8000  (interactive docs at /docs)
```

## Endpoints

| Method & path | Purpose |
|---------------|---------|
| `GET /users` | List users (pick an acting user) |
| `POST /quizzes` | Create a quiz |
| `GET /quizzes` | List quizzes |
| `GET /quizzes/{quiz_id}` | Quiz detail (correct answers never exposed) |
| `POST /quizzes/{quiz_id}/attempts` | Start an attempt (`{"user_id": ...}`) |
| `GET /quizzes/{quiz_id}/attempts/{attempt_id}` | Attempt detail (full result once submitted) |
| `POST /quizzes/{quiz_id}/attempts/{attempt_id}/answers` | Save one answer |
| `POST /quizzes/{quiz_id}/attempts/{attempt_id}/submit` | Submit → score + async results email |
| `GET /attempts?user_id=...` | A user's attempt history across quizzes |

## How it works

- **Correct options are never sent to the client** while taking a quiz — input and output schemas
  are kept separate, and correctness/explanations appear only after submission.
- **Exactly one correct option per question** is enforced in the database (a partial unique index).
- **Resume / retake**: at most one in-progress attempt per (user, quiz); submitting frees the user
  to start a fresh attempt while previous ones stay intact.
- **Notifications use the outbox pattern**: submitting writes a `pending` notification in the same
  transaction as the result, then a FastAPI background task scans the table and (mock) sends it.
  A startup sweep retries anything left `pending`, so a crash can't lose an email.

## Project layout

```
app/
  config.py        # settings (pydantic-settings)
  db.py            # engine, session, declarative base
  models/          # ORM models (one per entity)
  schemas.py       # Pydantic request/response models
  services/        # business logic (scoring, quizzes, attempts, notifications)
  api.py           # thin routers
  main.py          # app factory + lifespan
migrations/        # Alembic
scripts/seed.py    # sample data
tests/             # pytest (unit + API)
```

## Tests

```bash
pytest                          # unit + API tests against the quiz_test database
ruff format . && ruff check .   # format and lint
```
