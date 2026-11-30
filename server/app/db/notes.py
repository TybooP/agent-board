from dataclasses import dataclass
from datetime import datetime

from app.core.types import NoteKind, NoteRecord
from app.db.records import to_note_record
from app.db.tables import Notes
from sqlalchemy import select
from sqlalchemy.orm import Session


@dataclass(frozen=True)
class NewNote:
    email: str
    repo: str
    branch: str
    kind: NoteKind
    text: str


def save_note(session: Session, note: NewNote) -> None:
    session.add(
        Notes(
            email=note.email,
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
