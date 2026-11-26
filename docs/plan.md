# Quiz App — Plan

Living planning doc. Scope, schema, and the first Alembic migration. Updated as decisions change.

## 1. Scope

A simple but functional quiz app.

A user sees a list of quizzes, starts an **attempt**, answers each question (exactly one option is
correct and is **never revealed** before submission), and submits to receive:

- an overall **score**,
- per-question **correctness** + **explanation**,
- a **motivation message** (derived from the score band).

Submitting a completed attempt **asynchronously** triggers a **mocked results email**
(a `notification` row + background "send"). Users can view their **attempt history** and **retake**
a quiz: each retake is a new `attempt`; previous attempts are preserved. An abandoned (in-progress)
attempt is **resumable** — the user returns to where they left off.

**Out of scope for now:** auth / JWT / passwords, quiz editing (quizzes are seeded and treated as
immutable), and guessable-ID / enumeration concerns.

## 2. Entities & relationships

```
user     1───∞ attempt
quiz     1───∞ question        quiz 1───∞ attempt
question 1───∞ option          question 1───∞ attempt_answer
attempt  1───∞ attempt_answer  option   1───∞ attempt_answer (selected)
attempt  1───∞ notification
```

## 3. Locked decisions

| Topic | Decision |
|-------|----------|
| Primary keys | Integer autoincrement on every table |
| History integrity | Quizzes immutable for now. `attempt_answer` keeps FK refs **and** snapshots `is_correct`. FKs to `question`/`option` are `ON DELETE RESTRICT` to protect historical attempts |
| One correct option | Enforced at DB: partial unique index `UNIQUE(question_id) WHERE is_correct` |
| Unanswered questions | Not allowed at submit. `selected_option_id` is `NOT NULL`; an unanswered question has **no** `attempt_answer` row yet (this is what a resumed attempt reads) |
| Resume / single active attempt | At most one `in_progress` attempt per `(user_id, quiz_id)`: partial unique index `WHERE status = 'in_progress'` |
| Enums | Stored as `String` + `CHECK` constraint (keeps Alembic simple; no native PG enums) |
| Correct option exposure | Storage keeps `option.is_correct`; it is never serialized while an attempt is in progress — an output-schema (read model) concern, not a column |

## 4. Schema — first migration (all 7 tables)

All tables have `id` (integer PK) and `created_at` (timestamptz, not null, server default now).

### user
| Column | Type | Notes |
|--------|------|-------|
| email | text | not null, **unique** — notification recipient |
| name | text | nullable |

### quiz
| Column | Type | Notes |
|--------|------|-------|
| title | text | not null |
| description | text | nullable |

### question
| Column | Type | Notes |
|--------|------|-------|
| quiz_id | int FK → quiz.id | not null, `ON DELETE CASCADE` |
| text | text | not null |
| explanation | text | nullable — revealed only after submission |
| position | int | not null — ordering within the quiz |

### option
| Column | Type | Notes |
|--------|------|-------|
| question_id | int FK → question.id | not null, `ON DELETE CASCADE` |
| text | text | not null |
| is_correct | bool | not null, default false |
| position | int | not null — ordering within the question |

- **Index:** `uq_one_correct_option` — `UNIQUE (question_id) WHERE is_correct` (at most one correct
  per question; app ensures at least one exists).

### attempt
| Column | Type | Notes |
|--------|------|-------|
| user_id | int FK → user.id | not null |
| quiz_id | int FK → quiz.id | not null |
| status | text | not null, `CHECK IN ('in_progress','submitted')`, default `'in_progress'` |
| score | int | nullable until submitted — count of correct answers |
| total_questions | int | not null — snapshot at start, stable score denominator |
| started_at | timestamptz | not null |
| submitted_at | timestamptz | nullable |

- **Index:** `uq_active_attempt` — `UNIQUE (user_id, quiz_id) WHERE status = 'in_progress'`.

### attempt_answer
| Column | Type | Notes |
|--------|------|-------|
| attempt_id | int FK → attempt.id | not null, `ON DELETE CASCADE` |
| question_id | int FK → question.id | not null, `ON DELETE RESTRICT` |
| selected_option_id | int FK → option.id | not null, `ON DELETE RESTRICT` |
| is_correct | bool | nullable until submit; snapshot of correctness at submission |

- **Constraint:** `UNIQUE (attempt_id, question_id)` — one answer per question per attempt
  (upsert on re-answer while in progress).

### notification
| Column | Type | Notes |
|--------|------|-------|
| attempt_id | int FK → attempt.id | not null, `ON DELETE CASCADE` |
| to_email | text | not null — recipient snapshot |
| type | text | not null, e.g. `'attempt_result'` |
| status | text | not null, `CHECK IN ('pending','sent','failed')`, default `'pending'` |
| sent_at | timestamptz | nullable |

- **Constraint:** `UNIQUE (attempt_id, type)` — the async job cannot double-send.

## 5. API surface (finalized)

Attempts are nested under their quiz; a flat `GET /attempts` gives cross-quiz history.
Table names are the plural forms: `users`, `quizzes`, `questions`, `options`, `attempts`,
`attempt_answers`, `notifications`.

| Method & path | Purpose | Notes |
|---------------|---------|-------|
| `GET /users` | List users | No auth → used to pick the acting user |
| `POST /quizzes` | Create a quiz | — |
| `GET /quizzes` | List quizzes | — |
| `GET /quizzes/{quiz_id}` | Get a quiz + questions/options | Options returned **without** `is_correct` |
| `POST /quizzes/{quiz_id}/attempts` | **Start** an attempt | Creates the `in_progress` attempt |
| `GET /quizzes/{quiz_id}/attempts/{attempt_id}` | Attempt detail | In progress: no correctness. Submitted: correctness + explanation + score + motivation |
| `POST /quizzes/{quiz_id}/attempts/{attempt_id}/answers` | Save one answer | Upsert on re-answer while in progress |
| `POST /quizzes/{quiz_id}/attempts/{attempt_id}/submit` | Submit the attempt | Scores + fires async notification |
| `GET /attempts` | Cross-quiz attempt history for the user | — |

**Acting user (no auth):** passed explicitly for now (e.g. `user_id` in the body on start, query
param on list) — finalized when we build those routes.

## 6. Async notification flow

Submit → compute score + per-answer `is_correct` → set `attempt.status='submitted'`, `submitted_at` →
create `notification(status='pending')` → background task "sends" the mocked email (logged) → mark
`sent` (or `failed`). The `UNIQUE(attempt_id, type)` guard prevents duplicates.

## 7. Migration plan (next step, on approval)

1. SQLAlchemy 2.0 models (`Mapped` / `mapped_column`) under a single declarative `Base`, one small
   file per entity.
2. `pydantic-settings` config exposing `DATABASE_URL`; wire Alembic `env.py` to it and to `Base.metadata`.
3. `alembic revision --autogenerate` for the initial revision.
4. **Hand-edit** the migration to add what autogenerate misses: the two **partial** unique indexes
   (`WHERE` clauses) and the `CHECK` constraints on `status`.
5. Verify: run `alembic upgrade head` against the dev DB, inspect the emitted SQL, and confirm a
   clean `alembic downgrade base` round-trip. Report the actual command output.

## 8. Open questions

- ~~Start-attempt endpoint~~ → explicit `POST /quizzes/{quiz_id}/attempts`.
- ~~`answer`/`submit` path shape~~ → attempt-scoped, nested under the quiz.
- ~~Quiz creation path~~ → `POST /quizzes`.
- Acting-user mechanism (no auth): explicit `user_id` for now — confirm when building routes.
- Start when an `in_progress` attempt already exists: resume vs. `409` — decide at route time.
- Motivation message: computed at response time (not persisted) — confirm bands later.
