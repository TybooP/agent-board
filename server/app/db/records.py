from app.core.exceptions import BoardException
from app.core.types import (
    Answerer,
    NoteKind,
    NoteRecord,
    QuestionRecord,
    QuestionStatus,
    SessionRecord,
    SessionStatus,
)
from app.db.tables import Notes, Questions, Sessions


def to_session_record(row: Sessions) -> SessionRecord:
    return SessionRecord(
        session_id=row.session_id,
        email=row.email,
        repo=row.repo,
        branch=row.branch,
        goal=row.goal,
        summary=row.summary,
        head_commit=row.head_commit,
        uncommitted=row.uncommitted,
        status=parse_session_status(value=row.status),
        updated_at=row.updated_at,
    )


def to_note_record(row: Notes) -> NoteRecord:
    return NoteRecord(
        email=row.email,
        repo=row.repo,
        branch=row.branch,
        kind=parse_note_kind(value=row.kind),
        text=row.text,
        created_at=row.created_at,
    )


def to_question_record(row: Questions) -> QuestionRecord:
    return QuestionRecord(
        question_id=row.question_id,
        asker_email=row.asker_email,
        recipient_email=row.recipient_email,
        repo=row.repo,
        text=row.text,
        blocking=row.blocking,
        status=parse_question_status(value=row.status),
        answer=row.answer,
        answered_by=parse_answerer(value=row.answered_by),
        sources=tuple(row.sources),
        stand_in_guess=row.stand_in_guess,
        slack_channel=row.slack_channel,
        slack_thread_ts=row.slack_thread_ts,
        created_at=row.created_at,
    )


def parse_session_status(value: str) -> SessionStatus:
    match value:
        case "active" | "idle":
            return value
    raise BoardException(message=f"Unknown session status {value}")


def parse_note_kind(value: str) -> NoteKind:
    match value:
        case "goal" | "finding" | "decision" | "blocker":
            return value
    raise BoardException(message=f"Unknown note kind {value}")


def parse_question_status(value: str) -> QuestionStatus:
    match value:
        case "pending" | "answered" | "escalated":
            return value
    raise BoardException(message=f"Unknown question status {value}")


def parse_answerer(value: str | None) -> Answerer | None:
    match value:
        case None | "stand_in" | "human":
            return value
    raise BoardException(message=f"Unknown answerer {value}")
