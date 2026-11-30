from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from app.core.exceptions import BoardException
from app.core.types import QuestionRecord, StandInAnswer
from app.db.records import to_question_record
from app.db.tables import Questions
from sqlalchemy import func, select
from sqlalchemy.orm import Session


@dataclass(frozen=True)
class NewQuestion:
    asker_email: str
    recipient_email: str
    repo: str
    text: str
    blocking: bool


def save_question(session: Session, question: NewQuestion) -> QuestionRecord:
    row = Questions(
        asker_email=question.asker_email,
        recipient_email=question.recipient_email,
        repo=question.repo,
        text=question.text,
        blocking=question.blocking,
        status="pending",
        sources=[],
    )
    session.add(row)
    session.commit()
    return to_question_record(row=row)


def count_questions_since(
    session: Session, asker_email: str, since: datetime
) -> int:
    count = session.scalar(
        select(func.count())
        .select_from(Questions)
        .where(Questions.asker_email == asker_email)
        .where(Questions.created_at >= since)
    )
    return count or 0


def fetch_question(session: Session, question_id: UUID) -> QuestionRecord:
    return to_question_record(
        row=fetch_question_row(session=session, question_id=question_id)
    )


def fetch_question_by_thread(
    session: Session, slack_thread_ts: str
) -> QuestionRecord | None:
    row = session.scalar(
        select(Questions).where(Questions.slack_thread_ts == slack_thread_ts)
    )
    return None if row is None else to_question_record(row=row)


def save_stand_in_answer(
    session: Session, question_id: UUID, answer: StandInAnswer
) -> None:
    row = fetch_question_row(session=session, question_id=question_id)
    row.status = "answered"
    row.answer = answer.answer
    row.answered_by = "stand_in"
    row.sources = list(answer.sources)
    row.answered_at = datetime.now().astimezone()
    session.commit()


def save_escalation(
    session: Session, question_id: UUID, answer: StandInAnswer
) -> None:
    row = fetch_question_row(session=session, question_id=question_id)
    row.status = "escalated"
    row.stand_in_guess = answer.answer
    row.sources = list(answer.sources)
    session.commit()


def save_slack_thread(
    session: Session, question_id: UUID, channel: str, thread_ts: str
) -> None:
    row = fetch_question_row(session=session, question_id=question_id)
    row.slack_channel = channel
    row.slack_thread_ts = thread_ts
    session.commit()


def save_human_answer(
    session: Session, question_id: UUID, email: str, text: str
) -> QuestionRecord:
    row = fetch_question_row(session=session, question_id=question_id)
    if row.recipient_email != email:
        raise BoardException(
            message="Only the person the question was sent to can answer it",
            status_code=403,
        )
    row.status = "answered"
    row.answer = text
    row.answered_by = "human"
    row.asker_seen = False
    row.recipient_seen = True
    row.answered_at = datetime.now().astimezone()
    session.commit()
    return to_question_record(row=row)


def fetch_question_row(session: Session, question_id: UUID) -> Questions:
    row = session.get(Questions, question_id)
    if row is None:
        raise BoardException(
            message=f"No question {question_id}", status_code=404
        )
    return row
