import logging
from dataclasses import dataclass
from uuid import UUID

from app.answering.checkout import checkout_repository, choose_branch
from app.board.threads import start_question_thread
from app.core.config import (
    CLONE_DEPTH,
    GIT_LOG_LINES,
    HISTORY_NOTE_LIMIT,
    HISTORY_SESSION_LIMIT,
    STAND_IN_PROJECT_NOTE_LIMIT,
)
from app.core.types import (
    BoardException,
    ProjectView,
    QuestionRecord,
    StandInAnswer,
    TeammateHistory,
)
from app.db.projects import fetch_project_view
from app.db.questions import (
    fetch_question,
    save_escalation,
    save_stand_in_answer,
)
from app.db.sessions import fetch_teammate_history
from app.models.stand_in import StandInModel
from app.notify.notifiers import (
    Notifier,
    SlackThread,
    render_confirmation,
    render_escalation,
    render_question_answered,
)
from app.utils.links import details_link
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
        project = fetch_project_view(
            session=session,
            project_id=question.project_id,
            email=question.recipient_email,
            note_limit=STAND_IN_PROJECT_NOTE_LIMIT,
        )
    try:
        answer = run_stand_in(
            question=question, history=history, project=project, context=context
        )
    except BoardException as error:
        logger.exception(f"The stand-in failed on question {question_id}")
        answer = StandInAnswer(
            answer="(The stand-in could not answer this question.)",
            summary="The stand-in could not answer this, so it needs you.",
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
    project: ProjectView | None,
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
            question=question,
            history=history,
            checkout=checkout,
            project=project,
        )


def hand_to_teammate(
    question: QuestionRecord, answer: StandInAnswer, context: AnsweringContext
) -> None:
    with Session(context.engine) as session:
        escalated = save_escalation(
            session=session, question_id=question.question_id, answer=answer
        )
    context.notifier.reply_in_thread(
        thread=question_thread(question=question, context=context),
        text=render_escalation(
            question=escalated,
            link=details_link(question_id=question.question_id),
        ),
    )
    logger.info(f"Question {question.question_id} went to the teammate")


def record_stand_in_answer(
    question: QuestionRecord, answer: StandInAnswer, context: AnsweringContext
) -> None:
    with Session(context.engine) as session:
        answered = save_stand_in_answer(
            session=session, question_id=question.question_id, answer=answer
        )
    thread = question_thread(question=question, context=context)
    link = details_link(question_id=question.question_id)
    context.notifier.reply_in_thread(
        thread=thread,
        text=render_question_answered(question=answered, link=link),
    )
    if question.blocking:
        context.notifier.reply_in_thread(
            thread=thread,
            text=render_confirmation(question=answered),
        )
    logger.info(f"The stand-in answered question {question.question_id}")


def question_thread(
    question: QuestionRecord, context: AnsweringContext
) -> SlackThread:
    if question.slack_thread_ts:
        return SlackThread(
            channel=question.slack_channel, thread_ts=question.slack_thread_ts
        )
    with Session(context.engine) as session:
        return start_question_thread(
            session=session, question=question, notifier=context.notifier
        )
