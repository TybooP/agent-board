from typing import Annotated
from uuid import UUID

from app.answering.answer import AnsweringContext, answer_question
from app.answering.connections import scan_org
from app.answering.summarize import SummaryContext, summarize_session
from app.board.reminders import send_due_reminders
from app.board.replies import ReplyContext, classify_and_handle_reply
from app.core.auth import verify_task_caller
from app.core.dependencies import (
    get_answering_context,
    get_notifier,
    get_reply_context,
    get_session,
    get_summary_context,
)
from app.notify.notifiers import Notifier
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

router = APIRouter(prefix="/tasks", dependencies=[Depends(verify_task_caller)])


@router.post("/answer/{question_id}")
def answer(
    question_id: UUID,
    context: Annotated[AnsweringContext, Depends(get_answering_context)],
) -> dict[str, str]:
    answer_question(question_id=question_id, context=context)
    return {"status": "ok"}


@router.post("/summarize/{session_id}")
def summarize(
    session_id: str,
    context: Annotated[SummaryContext, Depends(get_summary_context)],
) -> dict[str, str]:
    summarize_session(session_id=session_id, context=context)
    return {"status": "ok"}


@router.post("/reply/{reply_id}")
def reply(
    reply_id: UUID,
    context: Annotated[ReplyContext, Depends(get_reply_context)],
) -> dict[str, str]:
    classify_and_handle_reply(reply_id=reply_id, context=context)
    return {"status": "ok"}


@router.post("/sweep")
def sweep(
    session: Annotated[Session, Depends(get_session)],
    notifier: Annotated[Notifier, Depends(get_notifier)],
) -> dict[str, int]:
    return {"reminders": send_due_reminders(session=session, notifier=notifier)}


@router.post("/scan/{session_id}")
def scan(
    session_id: str,
    context: Annotated[SummaryContext, Depends(get_summary_context)],
) -> dict[str, str]:
    scan_org(
        session_id=session_id,
        engine=context.engine,
        client=context.anthropic_client,
        notifier=context.notifier,
    )
    return {"status": "ok"}
