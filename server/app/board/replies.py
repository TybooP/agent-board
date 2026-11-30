from uuid import UUID

from app.db.questions import save_reply
from app.notify.notifiers import (
    Notifier,
    SlackThread,
    render_asked_back,
    render_asker_reply,
    render_question_answered,
)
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
    thread = SlackThread(
        channel=question.slack_channel, thread_ts=question.slack_thread_ts
    )
    if email == question.asker_email:
        notifier.reply_in_thread(
            thread=thread,
            text="over to you."
            if from_slack
            else render_asker_reply(question=question),
            mention_email=question.recipient_email,
        )
        return f"Sent your reply to {question.recipient_email}."
    if question.status == "clarifying":
        notifier.reply_in_thread(
            thread=thread,
            text="over to you. Your agent also sees this on its next prompt."
            if from_slack
            else render_asked_back(question=question),
            mention_email=question.asker_email,
        )
        return (
            f"Asked {question.asker_email} back. Their reply arrives on a "
            "later prompt."
        )
    if not from_slack:
        notifier.reply_in_thread(
            thread=thread, text=render_question_answered(question=question)
        )
    return f"Sent your answer to {question.asker_email}'s agent."
