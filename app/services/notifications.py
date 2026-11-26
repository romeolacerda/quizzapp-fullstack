"""Outbox dispatcher: scan the notification table and (mock) send pending emails."""

import logging
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from app.models.notification import Notification

logger = logging.getLogger(__name__)


def _send_email(to_email: str, subject: str, body: str) -> None:
    """Mocked email send — logs instead of hitting a real provider."""
    logger.info("Email -> %s | %s | %s", to_email, subject, body)


def dispatch_pending_notifications(session_factory: sessionmaker) -> int:
    """Send every pending notification in the outbox. Returns the number processed.

    Durable by design: pending rows survive a crash, so a later call (per-submit
    background task or the startup sweep) will pick them up and retry.
    """
    processed = 0
    with session_factory() as db:
        pending = (
            db.execute(select(Notification).where(Notification.status == "pending")).scalars().all()
        )
        for note in pending:
            try:
                _send_email(
                    note.to_email,
                    "Your quiz results",
                    f"Your attempt #{note.attempt_id} has been graded.",
                )
                note.status = "sent"
                note.sent_at = datetime.now(UTC)
            except Exception:
                logger.exception("Failed to send notification %s", note.id)
                note.status = "failed"
            processed += 1
        db.commit()
    return processed
