import logging
from dataclasses import dataclass
from uuid import UUID

import anthropic
from app.db.questions import fetch_question, save_reply, take_pending_reply
from app.models.reply_intent import ReplyIntentModel
from app.notify.notifiers import (
    Notifier,
    SlackThread,
    render_asked_back,
    render_asker_reply,
    render_question_answered,
)
from app.utils.links import details_link
from sqlalchemy import Engine
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ReplyContext:
    engine: Engine
    notifier: Notifier
    anthropic_client: anthropic.Anthropic


def handle_reply(
    session: Session,
    question_id: UUID,
    email: str,
    text: str,
    notifier: Notifier,
    from_slack: bool,
    asks_back: bool,
) -> str:
    question = save_reply(
        session=session,
        question_id=question_id,
        email=email,
        text=text,
        asks_back=asks_back,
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
            thread=thread,
            text=render_question_answered(
                question=question,
                link=details_link(question_id=question.question_id),
            ),
        )
    return f"Sent your answer to {question.asker_email}'s agent."


def classify_and_handle_reply(reply_id: UUID, context: ReplyContext) -> None:
    with Session(context.engine) as session:
        pending = take_pending_reply(session=session, reply_id=reply_id)
        if pending is None:
            logger.info(f"Reply {reply_id} was already handled")
            return
        question = fetch_question(
            session=session, question_id=pending.question_id
        )
    asks_back = ReplyIntentModel.generate(
        question=question, reply=pending.text, client=context.anthropic_client
    )
    with Session(context.engine) as session:
        handle_reply(
            session=session,
            question_id=pending.question_id,
            email=pending.email,
            text=pending.text,
            notifier=context.notifier,
            from_slack=True,
            asks_back=asks_back,
        )
    kind = "a question back" if asks_back else "an answer"
    logger.info(f"Reply {reply_id} was {kind}")
