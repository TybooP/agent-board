from app.core.types import TeammateHistory
from app.db.notes import fetch_teammate_notes
from app.db.records import to_session_record
from app.db.tables import Sessions
from sqlalchemy import case, select
from sqlalchemy.orm import Session


def fetch_teammate_history(
    session: Session,
    email: str,
    repo: str,
    session_limit: int,
    note_limit: int,
) -> TeammateHistory:
    same_repo_first = case((Sessions.repo == repo, 0), else_=1)
    rows = session.scalars(
        select(Sessions)
        .where(Sessions.email == email)
        .order_by(same_repo_first, Sessions.updated_at.desc())
        .limit(session_limit)
    )
    return TeammateHistory(
        email=email,
        sessions=tuple(to_session_record(row=row) for row in rows),
        notes=fetch_teammate_notes(
            session=session, email=email, limit=note_limit
        ),
    )
