from datetime import datetime
from uuid import UUID

from app.core.types import (
    BoardException,
    NoteRecord,
    ProjectMemberRecord,
    ProjectNudge,
    ProjectRecord,
    ProjectView,
)
from app.db.notes import to_note_record
from app.db.tables import Notes, ProjectMembers, Projects, Questions
from sqlalchemy import func, select
from sqlalchemy.orm import Session


def save_project(
    session: Session,
    owner_email: str,
    name: str,
    goal: str,
    repo: str,
    people: tuple[str, ...],
) -> ProjectRecord:
    row = Projects(name=name, goal=goal, repo=repo, owner_email=owner_email)
    row.members.append(ProjectMembers(email=owner_email, joined=True))
    row.members.extend(ProjectMembers(email=email) for email in people)
    session.add(row)
    session.commit()
    return to_project_record(row=row)


def save_project_thread(
    session: Session, project_id: UUID, channel: str, thread_ts: str
) -> None:
    row = fetch_project_row(session=session, project_id=project_id)
    row.slack_channel = channel
    row.slack_thread_ts = thread_ts
    session.commit()


def fetch_project_row(session: Session, project_id: UUID) -> Projects:
    row = session.get(Projects, project_id)
    if row is None:
        raise BoardException(
            message=f"No project {project_id}", status_code=404
        )
    return row


def fetch_project_by_thread(
    session: Session, slack_thread_ts: str
) -> ProjectRecord | None:
    row = session.scalar(
        select(Projects).where(Projects.slack_thread_ts == slack_thread_ts)
    )
    return None if row is None else to_project_record(row=row)


def fetch_member_project(
    session: Session, project_id: UUID, email: str
) -> ProjectRecord:
    project = to_project_record(
        row=fetch_project_row(session=session, project_id=project_id)
    )
    if email not in {member.email for member in project.members}:
        raise BoardException(
            message=f"You are not in project {project_id}", status_code=403
        )
    return project


def save_join(session: Session, project_id: UUID, email: str) -> ProjectRecord:
    member = session.scalar(
        select(ProjectMembers)
        .where(ProjectMembers.project_id == project_id)
        .where(ProjectMembers.email == email)
    )
    if member is None:
        raise BoardException(
            message=f"You are not in project {project_id}", status_code=403
        )
    member.joined = True
    session.commit()
    return to_project_record(row=member.project)


def fetch_and_mark_projects(
    session: Session,
    email: str,
    only_new: bool,
    since: datetime,
    note_limit: int,
) -> tuple[ProjectView, ...]:
    members = session.scalars(
        select(ProjectMembers)
        .join(Projects)
        .where(ProjectMembers.email == email)
        .where(Projects.created_at >= since)
        .order_by(Projects.created_at)
    ).all()
    now = datetime.now().astimezone()
    views = []
    for member in members:
        notes = fetch_project_notes(
            session=session,
            project_id=member.project_id,
            exclude_email=email,
            after=member.last_seen_at if only_new else None,
            limit=note_limit,
        )
        new_invite = not member.joined and member.last_seen_at is None
        member.last_seen_at = now
        if only_new and not notes and not new_invite:
            continue
        views.append(
            ProjectView(
                project=to_project_record(row=member.project),
                notes=notes,
                invited=not member.joined,
            )
        )
    session.commit()
    return tuple(views)


def fetch_project_notes(
    session: Session,
    project_id: UUID,
    exclude_email: str,
    after: datetime | None,
    limit: int,
) -> tuple[NoteRecord, ...]:
    query = (
        select(Notes)
        .where(Notes.project_id == project_id)
        .where(Notes.email != exclude_email)
    )
    if after is not None:
        query = query.where(Notes.created_at > after)
    rows = session.scalars(query.order_by(Notes.created_at.desc()).limit(limit))
    return tuple(reversed([to_note_record(row=row) for row in rows]))


def fetch_project_view(
    session: Session, project_id: UUID | None, email: str, note_limit: int
) -> ProjectView | None:
    if project_id is None:
        return None
    project = to_project_record(
        row=fetch_project_row(session=session, project_id=project_id)
    )
    return ProjectView(
        project=project,
        notes=fetch_project_notes(
            session=session,
            project_id=project_id,
            exclude_email="",
            after=None,
            limit=note_limit,
        ),
        invited=any(
            member.email == email and not member.joined
            for member in project.members
        ),
    )


def fetch_due_project_nudges(
    session: Session, created_before: datetime, activity_threshold: int
) -> tuple[ProjectNudge, ...]:
    members = session.scalars(
        select(ProjectMembers)
        .where(ProjectMembers.joined.is_(False))
        .where(ProjectMembers.mentioned.is_(False))
    ).all()
    nudges = []
    for member in members:
        activity = fetch_project_activity(
            session=session, project_id=member.project_id
        )
        if (
            member.project.created_at > created_before
            and activity < activity_threshold
        ):
            continue
        member.mentioned = True
        nudges.append(
            ProjectNudge(
                project=to_project_record(row=member.project),
                email=member.email,
                activity=activity,
            )
        )
    session.commit()
    return tuple(nudges)


def fetch_project_activity(session: Session, project_id: UUID) -> int:
    notes = session.scalar(
        select(func.count())
        .select_from(Notes)
        .where(Notes.project_id == project_id)
    )
    answers = session.scalar(
        select(func.count())
        .select_from(Questions)
        .where(Questions.project_id == project_id)
        .where(Questions.status != "pending")
    )
    return (notes or 0) + (answers or 0)


def to_project_record(row: Projects) -> ProjectRecord:
    return ProjectRecord(
        project_id=row.project_id,
        name=row.name,
        goal=row.goal,
        repo=row.repo,
        owner_email=row.owner_email,
        members=tuple(
            ProjectMemberRecord(email=member.email, joined=member.joined)
            for member in row.members
        ),
        slack_channel=row.slack_channel,
        slack_thread_ts=row.slack_thread_ts,
    )
