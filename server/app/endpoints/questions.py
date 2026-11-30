from typing import Annotated
from uuid import UUID

from app.answering.dispatch import Dispatcher
from app.board.asking import ask_question
from app.core.auth import verify_teammate
from app.core.dependencies import get_dispatcher, get_notifier, get_session
from app.core.requests import (
    QuestionRequest,
    QuestionResponse,
    ReplyRequest,
    TextResponse,
)
from app.core.types import Teammate
from app.db.inbox import fetch_and_mark_inbox
from app.db.questions import save_human_answer
from app.notify.notifiers import Notifier
from app.utils.briefing import render_inbox
from fastapi import APIRouter, BackgroundTasks, Depends
from sqlalchemy.orm import Session

router = APIRouter()


@router.post("/questions")
def ask(
    body: QuestionRequest,
    background: BackgroundTasks,
    teammate: Annotated[Teammate, Depends(verify_teammate)],
    session: Annotated[Session, Depends(get_session)],
    dispatcher: Annotated[Dispatcher, Depends(get_dispatcher)],
    notifier: Annotated[Notifier, Depends(get_notifier)],
) -> QuestionResponse:
    question = ask_question(
        session=session, asker_email=teammate.email, request=body
    )
    dispatcher.answer(question_id=question.question_id, background=background)
    notifier.question_asked(question=question)
    return QuestionResponse(
        question_id=question.question_id,
        recipient_email=question.recipient_email,
    )


@router.get("/inbox")
def inbox(
    teammate: Annotated[Teammate, Depends(verify_teammate)],
    session: Annotated[Session, Depends(get_session)],
) -> TextResponse:
    answers_for_me, sent_to_me = fetch_and_mark_inbox(
        session=session, email=teammate.email
    )
    return TextResponse(
        text=render_inbox(answers_for_me=answers_for_me, sent_to_me=sent_to_me)
    )


@router.post("/questions/{question_id}/reply")
def reply(
    question_id: UUID,
    body: ReplyRequest,
    teammate: Annotated[Teammate, Depends(verify_teammate)],
    session: Annotated[Session, Depends(get_session)],
    notifier: Annotated[Notifier, Depends(get_notifier)],
) -> TextResponse:
    question = save_human_answer(
        session=session,
        question_id=question_id,
        email=teammate.email,
        text=body.text,
    )
    notifier.question_answered(question=question)
    return TextResponse(
        text=f"Sent your answer to {question.asker_email}'s agent."
    )
