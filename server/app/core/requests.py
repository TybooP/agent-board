from uuid import UUID

from app.core.config import TRANSCRIPT_TAIL_MAX_CHARACTERS
from app.core.types import NoteKind
from pydantic import BaseModel, Field


class SessionPlaceRequest(BaseModel):
    session_id: str = Field(min_length=1, max_length=200)
    repo: str = Field(min_length=1, max_length=300)
    branch: str = Field(default="", max_length=300)


class SessionTurnRequest(SessionPlaceRequest):
    head_commit: str = Field(default="", max_length=100)
    uncommitted: str = Field(default="", max_length=5000)
    transcript_tail: str = Field(
        default="", max_length=TRANSCRIPT_TAIL_MAX_CHARACTERS
    )


class NoteRequest(BaseModel):
    repo: str = Field(min_length=1, max_length=300)
    branch: str = Field(default="", max_length=300)
    kind: NoteKind = "note"
    text: str = Field(min_length=1, max_length=4000)


class QuestionRequest(BaseModel):
    repo: str = Field(min_length=1, max_length=300)
    text: str = Field(min_length=1, max_length=4000)
    recipient_email: str = Field(default="", max_length=300)
    blocking: bool = False


class ReplyRequest(BaseModel):
    text: str = Field(min_length=1, max_length=4000)


class TextResponse(BaseModel):
    text: str


class KeyResponse(BaseModel):
    key: str
    expires_at: int


class QuestionResponse(BaseModel):
    question_id: UUID
    recipient_email: str


class SessionIdRequest(BaseModel):
    session_id: str = Field(min_length=1, max_length=200)
