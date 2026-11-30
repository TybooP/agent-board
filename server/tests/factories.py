from datetime import UTC, datetime
from uuid import UUID

from app.core.types import QuestionRecord, SessionRecord, TeammateHistory

MOMENT = datetime(2026, 11, 30, 12, 0, tzinfo=UTC)


def build_question(**overrides: object) -> QuestionRecord:
    values: dict[str, object] = {
        "question_id": UUID("00000000-0000-0000-0000-000000000001"),
        "asker_email": "bob@example.com",
        "recipient_email": "alice@example.com",
        "repo": "github.com/acme/engine",
        "text": "Why does the scheduler retry twice?",
        "blocking": False,
        "status": "answered",
        "answer": "Because the queue drops the first attempt.",
        "answered_by": "stand_in",
        "sources": ("sim/scheduler.py",),
        "stand_in_guess": "",
        "slack_channel": "",
        "slack_thread_ts": "",
        "created_at": MOMENT,
    }
    values.update(overrides)
    return QuestionRecord(**values)


def build_session(repo: str, branch: str) -> SessionRecord:
    return SessionRecord(
        session_id=f"session-{branch}",
        email="alice@example.com",
        repo=repo,
        branch=branch,
        goal="Fix retries",
        summary="",
        head_commit="abc1234",
        uncommitted="",
        status="active",
        updated_at=MOMENT,
    )


def build_history(sessions: tuple[SessionRecord, ...]) -> TeammateHistory:
    return TeammateHistory(
        email="alice@example.com", sessions=sessions, notes=()
    )
