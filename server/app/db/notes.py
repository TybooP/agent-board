from datetime import datetime
from uuid import UUID

from app.core.requests import NoteRequest
from app.core.types import NoteRecord
from app.db.tables import Notes
from sqlalchemy import select
from sqlalchemy.orm import Session


def save_note(session: Session, email: str, note: NoteRequest) -> None:
    session.add(
        Notes(
            email=email,
            repo=note.repo,
            branch=note.branch,
            kind=note.kind,
            text=note.text,
        )
    )
    session.commit()


def fetch_recent_notes(
    session: Session,
    repo: str,
    exclude_email: str,
    since: datetime,
    limit: int,
) -> tuple[NoteRecord, ...]:
    rows = session.scalars(
        select(Notes)
        .where(Notes.repo == repo)
        .where(Notes.email != exclude_email)
        .where(Notes.created_at >= since)
        .order_by(Notes.created_at.desc())
        .limit(limit)
    )
    return tuple(to_note_record(row=row) for row in rows)


def fetch_teammate_notes(
    session: Session, email: str, limit: int
) -> tuple[NoteRecord, ...]:
    rows = session.scalars(
        select(Notes)
        .where(Notes.email == email)
        .order_by(Notes.created_at.desc())
        .limit(limit)
    )
    return tuple(to_note_record(row=row) for row in rows)


def to_note_record(row: Notes) -> NoteRecord:
    return NoteRecord(
        note_id=row.note_id,
        email=row.email,
        repo=row.repo,
        kind=row.kind,
        text=row.text,
        created_at=row.created_at,
    )


def fetch_org_notes(
    session: Session,
    exclude_email: str,
    exclude_ids: set[UUID],
    since: datetime,
    limit: int,
) -> tuple[NoteRecord, ...]:
    rows = session.scalars(
        select(Notes)
        .where(Notes.email != exclude_email)
        .where(Notes.kind.in_(("decision", "finding", "blocker")))
        .where(Notes.created_at >= since)
        .order_by(Notes.created_at.desc())
        .limit(limit)
    )
    return tuple(
        to_note_record(row=row)
        for row in rows
        if row.note_id not in exclude_ids
    )
