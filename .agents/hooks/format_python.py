"""PostToolUse hook: format and lint a Python file right after Claude edits it.

- Runs `ruff format` and safe `ruff check --fix` on the edited file.
- Unused imports are NOT auto-removed (Claude often adds an import before using it).
- Remaining lint errors are sent back to Claude (exit code 2) so it can fix them.
- Never blocks or crashes the session: any unexpected problem exits 0.
"""

import json
import shutil
import subprocess
import sys


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return 0

    file_path = (payload.get("tool_input") or {}).get("file_path", "")
    if not file_path.endswith(".py"):
        return 0

    ruff = shutil.which("ruff")
    if ruff is None:
        return 0  # ruff not installed in this environment; skip silently

    subprocess.run([ruff, "format", "--quiet", file_path], check=False)
    subprocess.run(
        [ruff, "check", "--fix", "--unfixable", "F401", "--quiet", file_path],
        check=False,
        capture_output=True,
    )

    result = subprocess.run(
        [ruff, "check", "--output-format", "concise", file_path],
        check=False,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        print(f"ruff found issues in {file_path}:\n{result.stdout}", file=sys.stderr)
        return 2  # non-blocking for PostToolUse: the message is shown to Claude

    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:  # the hook must never break the session
        sys.exit(0)
