import json
import time
from typing import Annotated

from app.board.replies import handle_reply
from app.board.slack_events import (
    find_thread_question,
    parse_thread_reply,
    reply_is_allowed,
)
from app.core.config import SLACK_REQUEST_MAX_AGE_SECONDS, SLACK_SIGNING_SECRET
from app.core.dependencies import get_notifier, get_session
from app.notify.notifiers import Notifier
from app.notify.signature import verify_slack_signature
from fastapi import APIRouter, Depends, Header, Request
from sqlalchemy.orm import Session

router = APIRouter(prefix="/slack")


@router.post("/events")
async def slack_events(
    request: Request,
    session: Annotated[Session, Depends(get_session)],
    notifier: Annotated[Notifier, Depends(get_notifier)],
    x_slack_request_timestamp: Annotated[str, Header()],
    x_slack_signature: Annotated[str, Header()],
    x_slack_retry_num: Annotated[str, Header()] = "",
) -> dict[str, str]:
    body = await request.body()
    verify_slack_signature(
        signing_secret=SLACK_SIGNING_SECRET,
        timestamp=x_slack_request_timestamp,
        body=body,
        signature=x_slack_signature,
        now=time.time(),
        max_age_seconds=SLACK_REQUEST_MAX_AGE_SECONDS,
    )
    payload = json.loads(body)
    if payload.get("type") == "url_verification":
        return {"challenge": str(payload.get("challenge", ""))}
    reply = parse_thread_reply(payload=payload)
    if reply is None or x_slack_retry_num:
        return {"status": "ignored"}
    question = find_thread_question(session=session, reply=reply)
    if question is None:
        return {"status": "ignored"}
    email = notifier.user_email(user_id=reply.user)
    if not reply_is_allowed(question=question, email=email):
        return {"status": "ignored"}
    handle_reply(
        session=session,
        question_id=question.question_id,
        email=email,
        text=reply.text,
        notifier=notifier,
        from_slack=True,
    )
    return {"status": "ok"}
