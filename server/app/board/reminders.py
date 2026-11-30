import logging
from datetime import datetime, timedelta

from app.core.config import REMINDER_DELAY_MINUTES
from app.db.questions import fetch_due_reminders
from app.notify.notifiers import Notifier, SlackThread, render_reminder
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
            mention_email=question.asker_email
            if question.status == "clarifying"
            else question.recipient_email,
        )
    logger.info(f"Sent {len(due)} reminders")
    return len(due)
