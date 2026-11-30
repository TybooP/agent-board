from typing import Annotated
from uuid import UUID

from app.answering.answer import AnsweringContext, answer_question
from app.answering.summarize import SummaryContext, summarize_session
from app.core.auth import verify_task_caller
from app.core.dependencies import get_answering_context, get_summary_context
from fastapi import APIRouter, Depends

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
