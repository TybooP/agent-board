from datetime import datetime

from app.core.types import NoteRecord, SessionRecord


def render_sessions(sessions: tuple[SessionRecord, ...]) -> str:
    if not sessions:
        return "(none)"
    return "\n\n".join(render_session(session=session) for session in sessions)


def render_session(session: SessionRecord) -> str:
    lines = [
        f"- {render_time(moment=session.updated_at)} · {session.repo}"
        f" @ {session.branch or 'no branch'} · {session.status}",
        f"  Goal: {session.goal or '(not summarised yet)'}",
    ]
    if session.summary:
        lines.append(f"  Summary: {session.summary}")
    if session.uncommitted:
        lines.append(f"  Uncommitted changes: {session.uncommitted}")
    return "\n".join(lines)


def render_notes(notes: tuple[NoteRecord, ...]) -> str:
    if not notes:
        return "(none)"
    return "\n".join(
        f"- {render_time(moment=note.created_at)} · {note.kind} · "
        f"{note.repo}: {note.text}"
        for note in notes
    )


def render_time(moment: datetime) -> str:
    return moment.strftime("%Y-%m-%d %H:%M %Z")
