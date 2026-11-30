from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Literal
from uuid import UUID

type NoteKind = Literal["goal", "finding", "decision", "blocker"]
type SessionStatus = Literal["active", "idle"]
type QuestionStatus = Literal["pending", "answered", "escalated"]
type Answerer = Literal["stand_in", "human"]


@dataclass(frozen=True)
class Teammate:
    email: str


@dataclass(frozen=True)
class SessionRecord:
    session_id: str
    email: str
    repo: str
    branch: str
    goal: str
    summary: str
    head_commit: str
    uncommitted: str
    status: SessionStatus
    updated_at: datetime


@dataclass(frozen=True)
class NoteRecord:
    email: str
    repo: str
    branch: str
    kind: NoteKind
    text: str
    created_at: datetime


@dataclass(frozen=True)
class QuestionRecord:
    question_id: UUID
    asker_email: str
    recipient_email: str
    repo: str
    text: str
    blocking: bool
    status: QuestionStatus
    answer: str
    answered_by: Answerer | None
    sources: tuple[str, ...]
    stand_in_guess: str
    slack_channel: str
    slack_thread_ts: str
    created_at: datetime


@dataclass(frozen=True)
class TeammateHistory:
    email: str
    sessions: tuple[SessionRecord, ...]
    notes: tuple[NoteRecord, ...]


@dataclass(frozen=True)
class Checkout:
    repo: str
    branch: str
    directory: Path
    branch_found: bool
    git_log: str


@dataclass(frozen=True)
class StandInAnswer:
    answer: str
    needs_human: bool
    reason: str
    sources: tuple[str, ...]


@dataclass(frozen=True)
class SearchHit:
    email: str
    repo: str
    kind: str
    text: str
    created_at: datetime


@dataclass(frozen=True)
class InboxItem:
    question_id: UUID
    heading: str
    body: str
