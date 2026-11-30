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
    def question_asked(self, question: QuestionRecord) -> None: ...

    def question_answered(self, question: QuestionRecord) -> None: ...

    def escalate(
        self, question: QuestionRecord, guess: StandInAnswer
    ) -> SlackThread: ...

    def ask_to_confirm(
        self, question: QuestionRecord, answer: StandInAnswer
    ) -> SlackThread: ...


class LogNotifier:
    def question_asked(self, question: QuestionRecord) -> None:
        logger.info(render_question_asked(question=question))

    def question_answered(self, question: QuestionRecord) -> None:
        logger.info(render_question_answered(question=question))

    def escalate(
        self, question: QuestionRecord, guess: StandInAnswer
    ) -> SlackThread:
        logger.info(render_escalation(question=question, guess=guess))
        return SlackThread(channel="", thread_ts="")

    def ask_to_confirm(
        self, question: QuestionRecord, answer: StandInAnswer
    ) -> SlackThread:
        logger.info(render_confirmation(question=question, answer=answer))
        return SlackThread(channel="", thread_ts="")


class SlackNotifier:
    def __init__(self, client: SlackClient, mirror_channel: str):
        self._client = client
        self._mirror_channel = mirror_channel

    def question_asked(self, question: QuestionRecord) -> None:
        self._mirror(text=render_question_asked(question=question))

    def question_answered(self, question: QuestionRecord) -> None:
        self._mirror(text=render_question_answered(question=question))

    def escalate(
        self, question: QuestionRecord, guess: StandInAnswer
    ) -> SlackThread:
        return send_direct_message(
            client=self._client,
            email=question.recipient_email,
            text=render_escalation(question=question, guess=guess),
        )

    def ask_to_confirm(
        self, question: QuestionRecord, answer: StandInAnswer
    ) -> SlackThread:
        return send_direct_message(
            client=self._client,
            email=question.recipient_email,
            text=render_confirmation(question=question, answer=answer),
        )

    def _mirror(self, text: str) -> None:
        try:
            self._client.post_message(channel=self._mirror_channel, text=text)
        except (BoardException, httpx.HTTPError):
            logger.exception("The Slack mirror post failed")


def send_direct_message(
    client: SlackClient, email: str, text: str
) -> SlackThread:
    try:
        user_id = client.lookup_user_id(email=email)
        channel = client.open_direct_message(user_id=user_id)
        thread_ts = client.post_message(channel=channel, text=text)
    except (BoardException, httpx.HTTPError):
        logger.exception(
            f"The Slack DM to {email} failed. The question stays in their "
            "board inbox."
        )
        return SlackThread(channel="", thread_ts="")
    return SlackThread(channel=channel, thread_ts=thread_ts)


def render_question_asked(question: QuestionRecord) -> str:
    return (
        f":speech_balloon: *{question.asker_email}* asked "
        f"*{question.recipient_email}*'s agent about `{question.repo}`:\n"
        f"{quote(text=question.text)}"
    )


def render_question_answered(question: QuestionRecord) -> str:
    answerer = (
        f"{question.recipient_email} (in person)"
        if question.answered_by == "human"
        else f"{question.recipient_email}'s stand-in"
    )
    return (
        f":white_check_mark: *{answerer}* answered "
        f"*{question.asker_email}*:\n{quote(text=question.text)}\n\n"
        f"{question.answer}"
    )


def render_escalation(question: QuestionRecord, guess: StandInAnswer) -> str:
    return (
        f"*{question.asker_email}*'s agent asked you a question about "
        f"`{question.repo}`, and your stand-in needs you:\n"
        f"{quote(text=question.text)}\n\n"
        f"*Why it needs you:* {guess.reason}\n"
        f"*Its best guess:* {guess.answer}\n\n"
        "Reply in this thread. Your reply goes back to their agent, "
        'so "yes, that\'s right" is a fine answer.'
    )


def render_confirmation(question: QuestionRecord, answer: StandInAnswer) -> str:
    return (
        f"*{question.asker_email}* marked a question to you as blocking, "
        "so your stand-in answered it straight away:\n"
        f"{quote(text=question.text)}\n\n"
        f"*Its answer:* {answer.answer}\n\n"
        "If that is wrong, reply in this thread with the right answer. "
        "If it is right, you do not need to do anything."
    )


def quote(text: str) -> str:
    return "\n".join(f"> {line}" for line in text.splitlines())
