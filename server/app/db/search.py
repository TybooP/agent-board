from app.core.types import SearchHit
from app.db.tables import Notes, Sessions
from sqlalchemy import func, literal, select, union_all
from sqlalchemy.orm import Session


def search_board(
    session: Session, query: str, repo: str, limit: int
) -> tuple[SearchHit, ...]:
    search_query = func.websearch_to_tsquery(
        "english", " or ".join(query.split())
    )
    note_vector = func.to_tsvector("english", Notes.text)
    summary_vector = func.to_tsvector("english", Sessions.summary)
    notes = select(
        Notes.email,
        Notes.repo,
        Notes.kind.label("kind"),
        Notes.text.label("text"),
        Notes.created_at.label("created_at"),
        func.ts_rank(note_vector, search_query).label("rank"),
    ).where(note_vector.op("@@")(search_query))
    summaries = select(
        Sessions.email,
        Sessions.repo,
        literal("session summary").label("kind"),
        Sessions.summary.label("text"),
        Sessions.updated_at.label("created_at"),
        func.ts_rank(summary_vector, search_query).label("rank"),
    ).where(summary_vector.op("@@")(search_query))
    if repo:
        notes = notes.where(Notes.repo == repo)
        summaries = summaries.where(Sessions.repo == repo)
    combined = union_all(notes, summaries).subquery()
    rows = session.execute(
        select(combined).order_by(combined.c.rank.desc()).limit(limit)
    )
    return tuple(
        SearchHit(
            email=row.email,
            repo=row.repo,
            kind=row.kind,
            text=row.text,
            created_at=row.created_at,
        )
        for row in rows
    )
