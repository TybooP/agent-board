import logging
from dataclasses import dataclass
from typing import Protocol

import httpx
from app.core.exceptions import BoardException
from app.core.types import QuestionRecord, StandInAnswer
from app.notify.messages import (
    render_confirmation,
    render_escalation,
    render_question_answered,
    render_question_asked,
)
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
    user_id = client.lookup_user_id(email=email)
    channel = client.open_direct_message(user_id=user_id)
    thread_ts = client.post_message(channel=channel, text=text)
    return SlackThread(channel=channel, thread_ts=thread_ts)
