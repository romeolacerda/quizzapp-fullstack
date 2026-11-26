"""Pure scoring and motivation logic (no database access)."""


def percentage(score: int, total: int) -> int:
    """Return the score as a whole-number percentage (0 when there is nothing to grade)."""
    if total <= 0:
        return 0
    return round(score / total * 100)


def motivation_message(score: int, total: int) -> str:
    """Return an encouraging message based on the score band."""
    pct = percentage(score, total)
    if pct >= 100:
        return "Perfect score! Outstanding work!"
    if pct >= 80:
        return "Great work!"
    if pct >= 50:
        return "Nice effort — keep practicing!"
    return "Keep going — review the material and try again!"
