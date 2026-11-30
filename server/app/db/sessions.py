from dataclasses import dataclass
from datetime import datetime, timedelta

from app.core.exceptions import BoardException
from app.core.types import SessionRecord
from app.db.records import to_session_record
from app.db.tables import Sessions
from sqlalchemy import select
from sqlalchemy.orm import Session


@dataclass(frozen=True)
class SessionPlace:
    session_id: str
    email: str
    repo: str
    branch: str


@dataclass(frozen=True)
class SessionTurn:
    place: SessionPlace
    head_commit: str
    uncommitted: str
    transcript_tail: str


@dataclass(frozen=True)
class SummaryInput:
    session: SessionRecord
    transcript: str


def save_session_start(session: Session, place: SessionPlace) -> None:
    row = fetch_owned_session(session=session, place=place)
    row.repo = place.repo
    row.branch = place.branch
    row.status = "active"
    row.updated_at = datetime.now().astimezone()
    session.commit()


def save_session_turn(
    session: Session, turn: SessionTurn, summary_interval_seconds: int
) -> bool:
    row = fetch_owned_session(session=session, place=turn.place)
    now = datetime.now().astimezone()
    row.repo = turn.place.repo
    row.branch = turn.place.branch
    row.head_commit = turn.head_commit
    row.uncommitted = turn.uncommitted
    row.status = "active"
    row.updated_at = now
    if turn.transcript_tail:
        row.pending_transcript = turn.transcript_tail
    session.commit()
    if not row.pending_transcript:
        return False
    if row.summarized_at is None:
        return True
    due_at = row.summarized_at + timedelta(seconds=summary_interval_seconds)
    return now >= due_at


def save_session_end(session: Session, place: SessionPlace) -> bool:
    row = fetch_owned_session(session=session, place=place)
    row.status = "idle"
    row.updated_at = datetime.now().astimezone()
    session.commit()
    return bool(row.pending_transcript)


def save_session_summary(
    session: Session, session_id: str, goal: str, summary: str
) -> None:
    row = session.get(Sessions, session_id)
    if row is None:
        raise BoardException(message=f"No session {session_id}")
    row.goal = goal
    row.summary = summary
    row.pending_transcript = ""
    row.summarized_at = datetime.now().astimezone()
    session.commit()


def fetch_summary_input(session: Session, session_id: str) -> SummaryInput:
    row = session.get(Sessions, session_id)
    if row is None:
        raise BoardException(message=f"No session {session_id}")
    return SummaryInput(
        session=to_session_record(row=row), transcript=row.pending_transcript
    )


def fetch_owned_session(session: Session, place: SessionPlace) -> Sessions:
    row = session.get(Sessions, place.session_id)
    if row is None:
        row = Sessions(
            session_id=place.session_id,
            email=place.email,
            repo=place.repo,
            branch=place.branch,
        )
        session.add(row)
        return row
    if row.email != place.email:
        raise BoardException(
            message="This session belongs to someone else", status_code=403
        )
    return row


def fetch_active_sessions(
    session: Session, repo: str, active_since: datetime
) -> tuple[SessionRecord, ...]:
    rows = session.scalars(
        select(Sessions)
        .where(Sessions.repo == repo)
        .where(Sessions.status == "active")
        .where(Sessions.updated_at >= active_since)
        .order_by(Sessions.updated_at.desc())
    )
    return tuple(to_session_record(row=row) for row in rows)


def fetch_recent_summaries(
    session: Session, repo: str, exclude_email: str, limit: int
) -> tuple[SessionRecord, ...]:
    rows = session.scalars(
        select(Sessions)
        .where(Sessions.repo == repo)
        .where(Sessions.email != exclude_email)
        .where(Sessions.summary != "")
        .order_by(Sessions.updated_at.desc())
        .limit(limit)
    )
    return tuple(to_session_record(row=row) for row in rows)


def fetch_latest_teammate_in_repo(
    session: Session, repo: str, exclude_email: str
) -> str:
    email = session.scalar(
        select(Sessions.email)
        .where(Sessions.repo == repo)
        .where(Sessions.email != exclude_email)
        .order_by(Sessions.updated_at.desc())
        .limit(1)
    )
    if email is None:
        raise BoardException(
            message=f"Nobody else has worked on {repo} with the board yet. "
            "Name a recipient_email instead.",
            status_code=404,
        )
    return email
