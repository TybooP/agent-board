import logging
from dataclasses import dataclass
from typing import Protocol

import httpx
from app.core.types import BoardException, QuestionRecord, StandInAnswer
from app.notify.slack_client import SlackClient

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class SlackThread:
    channel: str
    thread_ts: str


class Notifier(Protocol):
    def start_thread(self, text: str) -> SlackThread: ...

    def reply_in_thread(
        self, thread: SlackThread, text: str, mention_email: str = ""
    ) -> None: ...

    def user_email(self, user_id: str) -> str: ...


class LogNotifier:
    def start_thread(self, text: str) -> SlackThread:
        logger.info(text)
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

    def start_thread(self, text: str) -> SlackThread:
        try:
            thread_ts = self._client.post_message(
                channel=self._channel, text=text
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
        f"{quote(text=question.text)}"
    )


def render_question_answered(question: QuestionRecord) -> str:
    answerer = (
        f"*{question.recipient_email}* answered in person"
        if question.answered_by == "human"
        else f"*{question.recipient_email}*'s stand-in answered "
        "(not confirmed by them)"
    )
    return f":white_check_mark: {answerer}:\n{question.answer}"


def render_escalation(guess: StandInAnswer) -> str:
    return (
        "your stand-in needs you for this question.\n"
        f"*Why:* {guess.reason}\n"
        f"*Its best guess:* {guess.answer}\n\n"
        "Reply in this thread. Your reply goes back to their agent, "
        'so "yes, that\'s right" is a fine answer. End your reply with "?" '
        "to ask them something first."
    )


def render_confirmation() -> str:
    return (
        "this question was marked blocking, so your stand-in answered it "
        "straight away. If the answer is wrong, reply in this thread with "
        "the right one. If it is right, you do not need to do anything."
    )


def render_asked_back(question: QuestionRecord) -> str:
    return (
        f":grey_question: *{question.recipient_email}* asked back:\n"
        f"{question.messages[-1].text}\n\n"
        "Reply in this thread, or let your agent answer on its next prompt."
    )


def render_asker_reply(question: QuestionRecord) -> str:
    return (
        f":speech_balloon: *{question.asker_email}* replied:\n"
        f"{question.messages[-1].text}"
    )


def quote(text: str) -> str:
    return "\n".join(f"> {line}" for line in text.splitlines())
