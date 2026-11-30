from datetime import datetime

from app.core.types import ConnectionRecord, FoundConnection, SessionRecord
from app.db.tables import Connections
from sqlalchemy import or_, select
from sqlalchemy.orm import Session


def fetch_connected_session_ids(session: Session, session_id: str) -> set[str]:
    rows = session.execute(
        select(
            Connections.first_session_id, Connections.second_session_id
        ).where(
            or_(
                Connections.first_session_id == session_id,
                Connections.second_session_id == session_id,
            )
        )
    )
    return {second if first == session_id else first for first, second in rows}


def save_connections(
    session: Session,
    source: SessionRecord,
    candidates: dict[str, SessionRecord],
    found: tuple[FoundConnection, ...],
) -> None:
    for connection in found:
        other = candidates[connection.other_session_id]
        session.add(
            Connections(
                first_session_id=source.session_id,
                first_email=source.email,
                first_repo=source.repo,
                first_goal=source.goal,
                second_session_id=other.session_id,
                second_email=other.email,
                second_repo=other.repo,
                second_goal=other.goal,
                reason=connection.reason,
                suggestion=connection.suggestion,
            )
        )
    session.commit()


def fetch_and_mark_connections(
    session: Session, email: str
) -> tuple[ConnectionRecord, ...]:
    rows = session.scalars(
        select(Connections)
        .where(
            or_(
                (Connections.first_email == email)
                & Connections.first_seen.is_(False),
                (Connections.second_email == email)
                & Connections.second_seen.is_(False),
            )
        )
        .order_by(Connections.created_at)
    ).all()
    for row in rows:
        if row.first_email == email:
            row.first_seen = True
        if row.second_email == email:
            row.second_seen = True
    records = tuple(to_connection_record(row=row) for row in rows)
    session.commit()
    return records


def fetch_recent_connections(
    session: Session, email: str, since: datetime, limit: int
) -> tuple[ConnectionRecord, ...]:
    rows = session.scalars(
        select(Connections)
        .where(
            or_(
                Connections.first_email == email,
                Connections.second_email == email,
            )
        )
        .where(Connections.created_at >= since)
        .order_by(Connections.created_at.desc())
        .limit(limit)
    )
    return tuple(to_connection_record(row=row) for row in rows)


def to_connection_record(row: Connections) -> ConnectionRecord:
    return ConnectionRecord(
        first_email=row.first_email,
        first_repo=row.first_repo,
        first_goal=row.first_goal,
        second_email=row.second_email,
        second_repo=row.second_repo,
        second_goal=row.second_goal,
        reason=row.reason,
        suggestion=row.suggestion,
    )
