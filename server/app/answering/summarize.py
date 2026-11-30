import logging
from dataclasses import dataclass

import anthropic
from app.db.sessions import fetch_summary_input, save_session_summary
from app.models.session_summary import SessionSummaryModel
from sqlalchemy import Engine
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class SummaryContext:
    engine: Engine
    anthropic_client: anthropic.Anthropic


def summarize_session(session_id: str, context: SummaryContext) -> None:
    with Session(context.engine) as session:
        summary_input = fetch_summary_input(
            session=session, session_id=session_id
        )
    if not summary_input.transcript:
        logger.info(f"Session {session_id} has nothing new to summarise")
        return
    goal, summary = SessionSummaryModel.generate(
        summary_input=summary_input, client=context.anthropic_client
    )
    with Session(context.engine) as session:
        save_session_summary(
            session=session, session_id=session_id, goal=goal, summary=summary
        )
    logger.info(f"Summarised session {session_id}")
