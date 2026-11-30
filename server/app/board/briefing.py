from datetime import datetime, timedelta

from app.core.config import (
    ACTIVE_WINDOW_SECONDS,
    BRIEFING_LOOKBACK_DAYS,
    BRIEFING_NOTE_LIMIT,
    BRIEFING_SUMMARY_LIMIT,
)
from app.db.inbox import fetch_and_mark_inbox, fetch_open_escalations
from app.db.notes import fetch_recent_notes
from app.db.sessions import fetch_active_sessions, fetch_recent_summaries
from app.utils.briefing import render_briefing, render_inbox
from sqlalchemy.orm import Session


def build_briefing(session: Session, email: str, repo: str) -> str:
    now = datetime.now().astimezone()
    active = fetch_active_sessions(
        session=session,
        repo=repo,
        active_since=now - timedelta(seconds=ACTIVE_WINDOW_SECONDS),
    )
    briefing = render_briefing(
        repo=repo,
        active=tuple(record for record in active if record.email != email),
        notes=fetch_recent_notes(
            session=session,
            repo=repo,
            exclude_email=email,
            since=now - timedelta(days=BRIEFING_LOOKBACK_DAYS),
            limit=BRIEFING_NOTE_LIMIT,
        ),
        summaries=fetch_recent_summaries(
            session=session,
            repo=repo,
            exclude_email=email,
            limit=BRIEFING_SUMMARY_LIMIT,
        ),
        escalations=fetch_open_escalations(session=session, email=email),
    )
    answers_for_me, sent_to_me = fetch_and_mark_inbox(
        session=session, email=email
    )
    answers_text = render_inbox(answers_for_me=answers_for_me, sent_to_me=())
    other_answers = tuple(
        question for question in sent_to_me if question.status == "answered"
    )
    stand_in_text = render_inbox(answers_for_me=(), sent_to_me=other_answers)
    return "\n\n".join(
        text for text in (briefing, answers_text, stand_in_text) if text
    )
