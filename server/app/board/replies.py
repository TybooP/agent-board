from uuid import UUID

from app.db.questions import save_reply
from app.notify.notifiers import Notifier, SlackThread, render_reply
from sqlalchemy.orm import Session


def handle_reply(
    session: Session,
    question_id: UUID,
    email: str,
    text: str,
    notifier: Notifier,
    from_slack: bool,
) -> str:
    question = save_reply(
        session=session, question_id=question_id, email=email, text=text
    )
    if not from_slack:
        notifier.reply_in_thread(
            thread=SlackThread(
                channel=question.slack_channel,
                thread_ts=question.slack_thread_ts,
            ),
            text=render_reply(email=email, text=text),
        )
    other = (
        question.recipient_email
        if email == question.asker_email
        else question.asker_email
    )
    return f"Sent to {other}. Their reply arrives on a later prompt."
