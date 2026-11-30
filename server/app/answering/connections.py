import logging
from datetime import datetime, timedelta

import anthropic
from app.core.config import (
    CONNECTIONS_CANDIDATE_LIMIT,
    CONNECTIONS_LOOKBACK_DAYS,
)
from app.db.connections import fetch_connected_session_ids, save_connections
from app.db.sessions import (
    fetch_connection_candidates,
    fetch_session_row,
    to_session_record,
)
from app.models.connections import ConnectionsModel
from sqlalchemy import Engine
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


def find_connections(
    session_id: str, engine: Engine, client: anthropic.Anthropic
) -> None:
    with Session(engine) as session:
        source = to_session_record(
            row=fetch_session_row(session=session, session_id=session_id)
        )
        connected = fetch_connected_session_ids(
            session=session, session_id=session_id
        )
        candidates = tuple(
            candidate
            for candidate in fetch_connection_candidates(
                session=session,
                exclude_email=source.email,
                since=datetime.now().astimezone()
                - timedelta(days=CONNECTIONS_LOOKBACK_DAYS),
                limit=CONNECTIONS_CANDIDATE_LIMIT,
            )
            if candidate.session_id not in connected
        )
    if not source.goal or not candidates:
        return
    found = ConnectionsModel.generate(
        source=source, candidates=candidates, client=client
    )
    if not found:
        logger.info(f"No new connections for session {session_id}")
        return
    with Session(engine) as session:
        save_connections(
            session=session,
            source=source,
            candidates={
                candidate.session_id: candidate for candidate in candidates
            },
            found=found,
        )
    logger.info(f"Found {len(found)} connections for session {session_id}")
