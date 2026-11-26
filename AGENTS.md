# Project guidelines

## Working agreement

- **I (the developer) own the design decisions.** When a requirement is ambiguous, ask instead of
  assuming. When there is more than one reasonable approach, present the options with trade-offs
  and let me choose.
- **Plan before non-trivial changes.** Propose a short plan (files to touch, approach, risks) and
  wait for my go-ahead before implementing.
- **Small steps.** Implement one step at a time. After each step: run the tests and the linter,
  then summarize what changed and what I should double-check.
- **Never claim something works without running it.** Report the command you ran and its result.
- **TDD for business logic** (scoring, performance message, submission rules, notification dispatch):
  1. Write the test first and run it. Show me the failing output (red).
  2. Implement the minimum to pass and run it again (green).
  3. Refactor only with tests passing.
  Never write the implementation and its tests in the same step.
- **Endpoints**: API tests may be written alongside the implementation, but every endpoint step
  ends with tests covering the success path and the main error cases (404/409/422).
- **Do not add dependencies without asking.**
- **No web search.** If documentation is needed, use only the official docs of the library.
- Do not modify or delete anything inside `.chat-history/`, except appending to the session log
  when asked to keep one.
- **Timestamps**: whenever a timestamp is needed (for example in the session log), get the real
  time by running `date -u +%Y-%m-%dT%H:%M:%SZ`. Never estimate it.

## Engineering conventions

- Python 3.12, type hints everywhere, small focused functions.
- **FastAPI**: thin routers; business logic lives in plain functions/services that are easy to unit
  test; dependencies injected with `Depends`.
- **Pydantic v2** for all request/response models. Every endpoint declares an explicit
  `response_model`. Never return ORM objects directly. Keep input and output schemas separate so
  internal fields are never exposed by accident.
- **SQLAlchemy 2.0** typed ORM (`Mapped`, `mapped_column`), one session per request via a
  dependency, explicit transaction boundaries.
- **Schema changes go through Alembic migrations.**
- **Configuration** via `pydantic-settings` from environment variables (see `.env.example`).
  No secrets in code.
- **Errors**: consistent HTTP status codes (404 not found, 409 conflict, 422 validation). Never
  leak stack traces to clients.
- **Logging** with the `logging` module, not `print`.
- **Tests** with pytest: pure logic is unit-tested without the database; API tests use
  `TestClient` against the test database; external services are mocked.

## Commands

```bash
docker compose up -d          # start PostgreSQL (main + test databases)
pytest                        # run tests
ruff format . && ruff check . # format and lint
alembic upgrade head          # apply migrations
```

Update this section with the app run command once the entrypoint exists.
