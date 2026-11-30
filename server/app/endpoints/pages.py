from typing import Annotated
from uuid import UUID

from app.core.config import LINK_SECRET
from app.core.dependencies import get_session
from app.core.types import BoardException
from app.db.questions import fetch_question
from app.utils.links import link_is_valid
from app.utils.pages import render_question_page
from fastapi import APIRouter, Depends
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session

router = APIRouter()

PAGE_HEADERS = {
    "Cache-Control": "no-store",
    "Referrer-Policy": "no-referrer",
    "X-Robots-Tag": "noindex",
}


@router.get("/q/{question_id}", response_class=HTMLResponse)
def question_page(
    question_id: UUID,
    key: str,
    session: Annotated[Session, Depends(get_session)],
) -> HTMLResponse:
    if not link_is_valid(question_id=question_id, key=key, secret=LINK_SECRET):
        raise BoardException(message="Not found", status_code=404)
    return HTMLResponse(
        content=render_question_page(
            question=fetch_question(session=session, question_id=question_id)
        ),
        headers=PAGE_HEADERS,
    )
