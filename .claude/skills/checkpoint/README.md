---
name: checkpoint
description: Close out the current step. Formats, lints and tests, gets an independent review from the code-reviewer subagent, and reports back before moving on. Use when the developer runs /checkpoint.
disable-model-invocation: true
---

Close out the step that was just implemented:

1. Run `ruff format .` and `ruff check .`. Fix lint errors that do not change behavior.
2. Run `pytest -q`. If something fails, explain why and propose a fix. Ask before changing
   behavior or tests.
3. Delegate a review of the current changes to the `code-reviewer` subagent.
4. Report back in this format:
   - **What changed**: 2–4 bullets
   - **Tests**: command run and result
   - **Reviewer findings**: as returned, by severity
   - **Suggested next step**
5. Stop and wait. The developer decides which findings to address.
