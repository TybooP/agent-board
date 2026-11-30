import logging
from dataclasses import dataclass
from typing import Protocol

import httpx
from app.core.config import REMINDER_DELAY_MINUTES
from app.core.types import (
    BoardException,
    FoundConnection,
    NoteKind,
    QuestionRecord,
    SessionRecord,
)
from app.notify.slack_client import SlackClient

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class SlackThread:
    channel: str
    thread_ts: str


class Notifier(Protocol):
    def start_thread(
        self, text: str, mention_emails: tuple[str, ...] = ()
    ) -> SlackThread: ...

    def reply_in_thread(
        self, thread: SlackThread, text: str, mention_email: str = ""
    ) -> None: ...

    def user_email(self, user_id: str) -> str: ...


class LogNotifier:
    def start_thread(
        self, text: str, mention_emails: tuple[str, ...] = ()
    ) -> SlackThread:
        logger.info(f"{' '.join(mention_emails)} {text}".strip())
        return SlackThread(channel="", thread_ts="")

    def reply_in_thread(
        self, thread: SlackThread, text: str, mention_email: str = ""
    ) -> None:
        logger.info(f"{mention_email} {text}".strip())

    def user_email(self, user_id: str) -> str:
        return ""


class SlackNotifier:
    def __init__(self, client: SlackClient, channel: str):
        self._client = client
        self._channel = channel

    def start_thread(
        self, text: str, mention_emails: tuple[str, ...] = ()
    ) -> SlackThread:
        mentions = "".join(
            self._mention(email=email) for email in mention_emails
        )
        try:
            thread_ts = self._client.post_message(
                channel=self._channel, text=f"{mentions}{text}"
            )
        except (BoardException, httpx.HTTPError):
            logger.exception("The Slack post failed")
            return SlackThread(channel="", thread_ts="")
        return SlackThread(channel=self._channel, thread_ts=thread_ts)

    def reply_in_thread(
        self, thread: SlackThread, text: str, mention_email: str = ""
    ) -> None:
        message = f"{self._mention(email=mention_email)}{text}"
        if not thread.thread_ts:
            self.start_thread(text=message)
            return
        try:
            self._client.post_message(
                channel=thread.channel, text=message, thread_ts=thread.thread_ts
            )
        except (BoardException, httpx.HTTPError):
            logger.exception("The Slack thread reply failed")

    def user_email(self, user_id: str) -> str:
        return self._client.user_email(user_id=user_id)

    def _mention(self, email: str) -> str:
        if not email:
            return ""
        try:
            return f"<@{self._client.lookup_user_id(email=email)}> "
        except (BoardException, httpx.HTTPError):
            logger.exception(f"Slack has no user for {email}")
            return f"{email}: "


def render_question_asked(question: QuestionRecord) -> str:
    return (
        f":speech_balloon: *{question.asker_email}* asked "
        f"*{question.recipient_email}*'s agent about `{question.repo}`:\n"
        f"{quote(text=shorten(text=question.text))}"
    )


def render_question_answered(question: QuestionRecord, link: str) -> str:
    if question.answered_by == "human":
        return (
            f":white_check_mark: *{question.recipient_email}* answered: "
            f"{shorten(text=question.answer)}"
        )
    return (
        f":robot_face: *{question.recipient_email}*'s stand-in answered "
        f"(not confirmed by them): {question.summary} <{link}|Details>"
    )


def render_escalation(question: QuestionRecord, link: str) -> str:
    return (
        f":raised_hand: Handed to *{question.recipient_email}*: "
        f"{question.summary} <{link}|Details>\n"
        "They see it in Claude Code. Slack mentions them only if it is still "
        f"waiting in {REMINDER_DELAY_MINUTES} minutes."
    )


def render_confirmation(question: QuestionRecord) -> str:
    return (
        "Answered straight away because the question is blocking. "
        f"*{question.recipient_email}* can correct it here or in Claude Code."
    )


def render_asked_back(question: QuestionRecord) -> str:
    return (
        f":grey_question: *{question.recipient_email}* asked back: "
        f"{shorten(text=question.messages[-1].text)}"
    )


def render_reminder(question: QuestionRecord, link: str) -> str:
    if question.status == "clarifying":
        return (
            f"still waiting for you: *{question.recipient_email}* asked "
            f"{shorten(text=question.messages[-1].text)} <{link}|Details> · "
            "reply in this thread."
        )
    return (
        f"still waiting for you: {question.summary} <{link}|Details> · reply "
        "in this thread."
    )


def render_asker_reply(question: QuestionRecord) -> str:
    return (
        f"*{question.asker_email}* replied: "
        f"{shorten(text=question.messages[-1].text)}"
    )


NOTE_ICONS = {
    "goal": ":dart:",
    "decision": ":compass:",
    "finding": ":bulb:",
    "blocker": ":construction:",
}


def render_note(email: str, repo: str, kind: NoteKind, text: str) -> str:
    return (
        f"{NOTE_ICONS[kind]} *{email}*'s agent, {kind} in `{repo}`: "
        f"{shorten(text=text)}"
    )


def render_new_connection(
    source: SessionRecord, other: SessionRecord, connection: FoundConnection
) -> str:
    if connection.kind == "conflict":
        return (
            f":warning: *{source.email}*'s and *{other.email}*'s work may "
            f"conflict: {shorten(text=connection.reason)} "
            f"_{connection.suggestion}_"
        )
    return (
        f":link: *{source.email}*'s work connects with *{other.email}*'s: "
        f"{shorten(text=connection.reason)} _{connection.suggestion}_"
    )


def shorten(text: str, limit: int = 280) -> str:
    flat = " ".join(text.split())
    return flat if len(flat) <= limit else f"{flat[: limit - 1]}…"


def quote(text: str) -> str:
    return "\n".join(f"> {line}" for line in text.splitlines())
