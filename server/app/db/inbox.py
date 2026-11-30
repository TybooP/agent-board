from app.core.types import QuestionRecord
from app.db.records import to_question_record
from app.db.tables import Questions
from sqlalchemy import select
from sqlalchemy.orm import Session


def fetch_and_mark_inbox(
    session: Session, email: str
) -> tuple[tuple[QuestionRecord, ...], tuple[QuestionRecord, ...]]:
    answers_for_me = list(
        session.scalars(
            select(Questions)
            .where(Questions.asker_email == email)
            .where(Questions.status == "answered")
            .where(Questions.asker_seen.is_(False))
            .order_by(Questions.answered_at)
        )
    )
    sent_to_me = list(
        session.scalars(
            select(Questions)
            .where(Questions.recipient_email == email)
            .where(Questions.status != "pending")
            .where(Questions.recipient_seen.is_(False))
            .order_by(Questions.created_at)
        )
    )
    for row in answers_for_me:
        row.asker_seen = True
    for row in sent_to_me:
        row.recipient_seen = True
    records = (
        tuple(to_question_record(row=row) for row in answers_for_me),
        tuple(to_question_record(row=row) for row in sent_to_me),
    )
    session.commit()
    return records


def fetch_open_escalations(
    session: Session, email: str
) -> tuple[QuestionRecord, ...]:
    rows = session.scalars(
        select(Questions)
        .where(Questions.recipient_email == email)
        .where(Questions.status == "escalated")
        .order_by(Questions.created_at)
    )
    return tuple(to_question_record(row=row) for row in rows)
