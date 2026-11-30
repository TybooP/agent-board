import logging
from dataclasses import dataclass

from app.core.types import QuestionRecord
from app.db.questions import fetch_question_by_thread
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ThreadReply:
    channel: str
    thread_ts: str
    user: str
    text: str


def parse_thread_reply(payload: dict[str, object]) -> ThreadReply | None:
    event = payload.get("event")
    if payload.get("type") != "event_callback" or not isinstance(event, dict):
        return None
    if event.get("type") != "message" or event.get("channel_type") not in (
        "channel",
        "group",
    ):
        return None
    if "bot_id" in event or "subtype" in event:
        return None
    channel = event.get("channel")
    thread_ts = event.get("thread_ts")
    user = event.get("user")
    text = event.get("text")
    if not (
        isinstance(channel, str)
        and isinstance(thread_ts, str)
        and isinstance(user, str)
        and isinstance(text, str)
        and text.strip()
    ):
        return None
    return ThreadReply(
        channel=channel, thread_ts=thread_ts, user=user, text=text.strip()
    )


def find_thread_question(
    session: Session, reply: ThreadReply
) -> QuestionRecord | None:
    question = fetch_question_by_thread(
        session=session, slack_thread_ts=reply.thread_ts
    )
    if question is None or question.slack_channel != reply.channel:
        logger.info(f"Slack thread {reply.thread_ts} is not a board question")
        return None
    return question


def reply_is_allowed(question: QuestionRecord, email: str) -> bool:
    if email == question.recipient_email:
        return True
    if email == question.asker_email and question.status == "clarifying":
        return True
    logger.info(f"Ignored a thread reply from {email or 'an unknown user'}")
    return False
