from datetime import datetime, timedelta
from typing import Annotated

from app.core.auth import verify_teammate
from app.core.config import ACTIVE_WINDOW_SECONDS, SEARCH_RESULT_LIMIT
from app.core.dependencies import get_notifier, get_session
from app.core.requests import NoteRequest, TextResponse
from app.core.types import Teammate
from app.db.notes import save_note
from app.db.search import search_board
from app.db.sessions import fetch_active_sessions
from app.notify.notifiers import Notifier, render_note
from app.utils.formatting import render_active, render_search
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

router = APIRouter()


@router.post("/notes")
def post_note(
    body: NoteRequest,
    teammate: Annotated[Teammate, Depends(verify_teammate)],
    session: Annotated[Session, Depends(get_session)],
    notifier: Annotated[Notifier, Depends(get_notifier)],
) -> TextResponse:
    save_note(session=session, email=teammate.email, note=body)
    notifier.start_thread(
        text=render_note(
            email=teammate.email, repo=body.repo, kind=body.kind, text=body.text
        )
    )
    return TextResponse(text=f"Posted your {body.kind} to the board.")


@router.get("/search")
def search(
    query: str,
    _teammate: Annotated[Teammate, Depends(verify_teammate)],
    session: Annotated[Session, Depends(get_session)],
    repo: str = "",
) -> TextResponse:
    hits = search_board(
        session=session, query=query, repo=repo, limit=SEARCH_RESULT_LIMIT
    )
    return TextResponse(text=render_search(hits=hits))


@router.get("/active")
def active(
    repo: str,
    teammate: Annotated[Teammate, Depends(verify_teammate)],
    session: Annotated[Session, Depends(get_session)],
) -> TextResponse:
    sessions = fetch_active_sessions(
        session=session,
        repo=repo,
        exclude_email=teammate.email,
        active_since=datetime.now().astimezone()
        - timedelta(seconds=ACTIVE_WINDOW_SECONDS),
    )
    return TextResponse(text=render_active(sessions=sessions))
