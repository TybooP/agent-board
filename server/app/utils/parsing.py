from app.core.types import BoardException, FoundConnection, StandInAnswer

STAND_IN_OUTPUT_SCHEMA = {
    "type": "object",
    "properties": {
        "answer": {"type": "string"},
        "summary": {"type": "string"},
        "needs_human": {"type": "boolean"},
        "reason": {"type": "string"},
        "sources": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["answer", "summary", "needs_human", "reason", "sources"],
    "additionalProperties": False,
}


def parse_stand_in_answer(output: object) -> StandInAnswer:
    if not isinstance(output, dict):
        raise BoardException(message="The stand-in returned no JSON object")
    answer = output.get("answer")
    summary = output.get("summary")
    needs_human = output.get("needs_human")
    reason = output.get("reason")
    sources = output.get("sources")
    if not isinstance(answer, str) or not answer.strip():
        raise BoardException(message="The stand-in returned no answer")
    if not isinstance(summary, str) or not summary.strip():
        raise BoardException(message="The stand-in returned no summary")
    if not isinstance(needs_human, bool) or not isinstance(reason, str):
        raise BoardException(message="The stand-in output has bad fields")
    if not isinstance(sources, list) or not all(
        isinstance(source, str) for source in sources
    ):
        raise BoardException(message="The stand-in sources are not strings")
    return StandInAnswer(
        answer=answer.strip(),
        summary=summary.strip(),
        needs_human=needs_human,
        reason=reason.strip(),
        sources=tuple(sources),
    )


def parse_summary(text: str) -> tuple[str, str]:
    goal_line, separator, summary = text.strip().partition("\n")
    if not separator or not goal_line.lower().startswith("goal:"):
        raise BoardException(
            message="The session summary does not start with a goal line"
        )
    return goal_line[len("goal:") :].strip(), summary.strip()


CONNECTIONS_OUTPUT_SCHEMA: dict[str, object] = {
    "type": "object",
    "properties": {
        "connections": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "candidate": {"type": "integer"},
                    "reason": {"type": "string"},
                    "suggestion": {"type": "string"},
                },
                "required": ["candidate", "reason", "suggestion"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["connections"],
    "additionalProperties": False,
}


def parse_connections(
    output: object, session_ids: dict[int, str], max_found: int
) -> tuple[FoundConnection, ...]:
    connections = (
        output.get("connections") if isinstance(output, dict) else None
    )
    if not isinstance(connections, list):
        raise BoardException(message="The connections output has no list")
    found: dict[str, FoundConnection] = {}
    for item in connections[:max_found]:
        connection = parse_connection(item=item, session_ids=session_ids)
        found[connection.other_session_id] = connection
    return tuple(found.values())


def parse_connection(
    item: object, session_ids: dict[int, str]
) -> FoundConnection:
    if not isinstance(item, dict):
        raise BoardException(message="A connection is not an object")
    candidate = item.get("candidate")
    reason = item.get("reason")
    suggestion = item.get("suggestion")
    if not isinstance(candidate, int) or candidate not in session_ids:
        raise BoardException(
            message=f"Unknown connection candidate {candidate}"
        )
    if not isinstance(reason, str) or not isinstance(suggestion, str):
        raise BoardException(message="A connection has no reason or suggestion")
    return FoundConnection(
        other_session_id=session_ids[candidate],
        reason=reason.strip(),
        suggestion=suggestion.strip(),
    )
