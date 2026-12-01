import logging
from datetime import datetime, timedelta

from app.core.config import (
    PROJECT_NUDGE_ACTIVITY,
    PROJECT_NUDGE_AFTER_HOURS,
    REMINDER_DELAY_MINUTES,
)
from app.db.projects import fetch_due_project_nudges
from app.db.questions import fetch_due_reminders
from app.notify.notifiers import (
    Notifier,
    SlackThread,
    render_project_nudge,
    render_reminder,
)
from app.utils.links import details_link
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


def send_due_reminders(session: Session, notifier: Notifier) -> int:
    due = fetch_due_reminders(
        session=session,
        waiting_before=datetime.now().astimezone()
        - timedelta(minutes=REMINDER_DELAY_MINUTES),
    )
    for question in due:
        notifier.reply_in_thread(
            thread=SlackThread(
                channel=question.slack_channel,
                thread_ts=question.slack_thread_ts,
            ),
            text=render_reminder(
                question=question,
                link=details_link(question_id=question.question_id),
            ),
            mention_email=question.recipient_email,
        )
    logger.info(f"Sent {len(due)} reminders")
    return len(due)


def send_project_nudges(session: Session, notifier: Notifier) -> int:
    due = fetch_due_project_nudges(
        session=session,
        created_before=datetime.now().astimezone()
        - timedelta(hours=PROJECT_NUDGE_AFTER_HOURS),
        activity_threshold=PROJECT_NUDGE_ACTIVITY,
    )
    for nudge in due:
        notifier.reply_in_thread(
            thread=SlackThread(
                channel=nudge.project.slack_channel,
                thread_ts=nudge.project.slack_thread_ts,
            ),
            text=render_project_nudge(nudge=nudge),
            mention_email=nudge.email,
        )
    logger.info(f"Sent {len(due)} project nudges")
    return len(due)
