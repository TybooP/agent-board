from typing import Annotated
from uuid import UUID

from app.answering.dispatch import Dispatcher
from app.board.projects import respond_to_project, start_project
from app.core.auth import verify_teammate
from app.core.dependencies import get_dispatcher, get_notifier, get_session
from app.core.requests import (
    ProjectRequest,
    ProjectResponse,
    ReplyRequest,
    TextResponse,
)
from app.core.types import Teammate
from app.db.projects import fetch_member_project
from app.notify.notifiers import Notifier
from app.utils.formatting import render_project_start
from fastapi import APIRouter, BackgroundTasks, Depends
from sqlalchemy.orm import Session

router = APIRouter(prefix="/projects")


@router.post("")
def start(
    body: ProjectRequest,
    background: BackgroundTasks,
    teammate: Annotated[Teammate, Depends(verify_teammate)],
    session: Annotated[Session, Depends(get_session)],
    notifier: Annotated[Notifier, Depends(get_notifier)],
    dispatcher: Annotated[Dispatcher, Depends(get_dispatcher)],
) -> ProjectResponse:
    project = start_project(
        session=session,
        owner_email=teammate.email,
        request=body,
        notifier=notifier,
        dispatcher=dispatcher,
        background=background,
    )
    return ProjectResponse(
        project_id=project.project_id,
        text=render_project_start(project=project),
    )


@router.post("/{project_id}/respond")
def respond(
    project_id: UUID,
    body: ReplyRequest,
    teammate: Annotated[Teammate, Depends(verify_teammate)],
    session: Annotated[Session, Depends(get_session)],
    notifier: Annotated[Notifier, Depends(get_notifier)],
) -> TextResponse:
    project = fetch_member_project(
        session=session, project_id=project_id, email=teammate.email
    )
    return TextResponse(
        text=respond_to_project(
            session=session,
            project=project,
            email=teammate.email,
            text=body.text,
            notifier=notifier,
            from_slack=False,
        )
    )
