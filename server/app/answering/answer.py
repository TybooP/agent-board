import logging
from dataclasses import dataclass
from uuid import UUID

from app.answering.checkout import checkout_repository, choose_branch
from app.core.config import (
    CLONE_DEPTH,
    GIT_LOG_LINES,
    HISTORY_NOTE_LIMIT,
    HISTORY_SESSION_LIMIT,
)
from app.core.exceptions import BoardException
from app.core.types import QuestionRecord, StandInAnswer, TeammateHistory
from app.db.history import fetch_teammate_history
from app.db.questions import (
    fetch_question,
    save_escalation,
    save_slack_thread,
    save_stand_in_answer,
)
from app.models.stand_in import StandInModel
from app.notify.notifiers import Notifier, SlackThread
from sqlalchemy import Engine
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class AnsweringContext:
    engine: Engine
    notifier: Notifier
    github_token: str


def answer_question(question_id: UUID, context: AnsweringContext) -> None:
    with Session(context.engine) as session:
        question = fetch_question(session=session, question_id=question_id)
        if question.status != "pending":
            logger.info(f"Question {question_id} is already {question.status}")
            return
        history = fetch_teammate_history(
            session=session,
            email=question.recipient_email,
            repo=question.repo,
            session_limit=HISTORY_SESSION_LIMIT,
            note_limit=HISTORY_NOTE_LIMIT,
        )
    try:
        answer = run_stand_in(
            question=question, history=history, context=context
        )
    except BoardException as error:
        logger.exception(f"The stand-in failed on question {question_id}")
        answer = StandInAnswer(
            answer="(The stand-in could not answer this question.)",
            needs_human=True,
            reason=f"The stand-in failed: {error.message}",
            sources=(),
        )
    if answer.needs_human:
        hand_to_teammate(question=question, answer=answer, context=context)
        return
    record_stand_in_answer(question=question, answer=answer, context=context)


def run_stand_in(
    question: QuestionRecord,
    history: TeammateHistory,
    context: AnsweringContext,
) -> StandInAnswer:
    with checkout_repository(
        repo=question.repo,
        branch=choose_branch(history=history, repo=question.repo),
        github_token=context.github_token,
        clone_depth=CLONE_DEPTH,
        log_lines=GIT_LOG_LINES,
    ) as checkout:
        return StandInModel.generate(
            question=question, history=history, checkout=checkout
        )


def hand_to_teammate(
    question: QuestionRecord, answer: StandInAnswer, context: AnsweringContext
) -> None:
    with Session(context.engine) as session:
        save_escalation(
            session=session, question_id=question.question_id, answer=answer
        )
    thread = context.notifier.escalate(question=question, guess=answer)
    save_thread(question=question, thread=thread, context=context)
    logger.info(f"Question {question.question_id} went to the teammate")


def record_stand_in_answer(
    question: QuestionRecord, answer: StandInAnswer, context: AnsweringContext
) -> None:
    with Session(context.engine) as session:
        save_stand_in_answer(
            session=session, question_id=question.question_id, answer=answer
        )
        answered = fetch_question(
            session=session, question_id=question.question_id
        )
    context.notifier.question_answered(question=answered)
    if question.blocking:
        thread = context.notifier.ask_to_confirm(
            question=question, answer=answer
        )
        save_thread(question=question, thread=thread, context=context)
    logger.info(f"The stand-in answered question {question.question_id}")


def save_thread(
    question: QuestionRecord, thread: SlackThread, context: AnsweringContext
) -> None:
    if not thread.thread_ts:
        return
    with Session(context.engine) as session:
        save_slack_thread(
            session=session,
            question_id=question.question_id,
            channel=thread.channel,
            thread_ts=thread.thread_ts,
        )
