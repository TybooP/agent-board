# ruff: noqa: E501
import json

import anthropic
from app.core.config import (
    CONNECTIONS_MAX_FOUND,
    CONNECTIONS_MAX_TOKENS,
    CONNECTIONS_MODEL,
)
from app.core.types import BoardException, FoundConnection, SessionRecord
from app.utils.parsing import CONNECTIONS_OUTPUT_SCHEMA, parse_connections
from app.utils.retry import retry


class ConnectionsModel:
    _BETAS = ["server-side-fallback-2026-07-01"]

    SYSTEM_INSTRUCTION = """You connect related work on a team that uses Claude Code. You get one person's current work and a numbered list of teammates' recent work, possibly in other repositories. Find the teammates whose work is genuinely connected to it.

Connected means at least one of these:
- One piece of work produces something the other consumes: an API, a data format, a config value, a model, a pipeline output.
- Both make decisions that constrain each other.
- They solve the same or a closely related problem, so they could share an approach or avoid duplicate work.
- One person has already learned something the other needs.

Not connected: only the same repository, the same language, or the same broad area of the product. People rarely touch the same files, so do not look for shared files. Look for shared meaning.

Be strict. Most of the time the right answer is no connections, and a weak connection costs people's attention. Return at most {max_found}.

For each connection:
- `candidate`: the number of the teammate's work in the list.
- `reason`: one sentence that names both pieces of work and says how they connect. Write it so both people understand it.
- `suggestion`: one short sentence on what they should do, for example share context, agree on something before either changes it, or ask a specific question.

Never include secrets, credentials or personal data."""

    PROMPT = """The current work, by {email} in {repo}:
Goal: {goal}
Summary: {summary}

Teammates' recent work:
{candidates}"""

    @classmethod
    def render(
        cls, source: SessionRecord, candidates: tuple[SessionRecord, ...]
    ) -> tuple[str, str]:
        listing = "\n\n".join(
            f"[{number}] {candidate.email} in {candidate.repo}\nGoal: {candidate.goal}\nSummary: {candidate.summary or '(none)'}"
            for number, candidate in enumerate(candidates, start=1)
        )
        return cls.SYSTEM_INSTRUCTION.format(
            max_found=CONNECTIONS_MAX_FOUND
        ), cls.PROMPT.format(
            email=source.email,
            repo=source.repo,
            goal=source.goal,
            summary=source.summary or "(none)",
            candidates=listing,
        )

    @classmethod
    @retry
    def generate(
        cls,
        source: SessionRecord,
        candidates: tuple[SessionRecord, ...],
        client: anthropic.Anthropic,
    ) -> tuple[FoundConnection, ...]:
        system, prompt = cls.render(source=source, candidates=candidates)
        response = client.beta.messages.create(
            model=CONNECTIONS_MODEL,
            max_tokens=CONNECTIONS_MAX_TOKENS,
            betas=cls._BETAS,
            fallbacks="default",
            output_config={
                "effort": "medium",
                "format": {
                    "type": "json_schema",
                    "schema": CONNECTIONS_OUTPUT_SCHEMA,
                },
            },
            system=system,
            messages=[{"role": "user", "content": prompt}],
        )
        if response.stop_reason == "refusal":
            raise BoardException(message="The connections request was refused")
        text = "".join(
            block.text for block in response.content if block.type == "text"
        )
        try:
            output = json.loads(text)
        except json.JSONDecodeError as error:
            raise BoardException(
                message="The connections output is not JSON"
            ) from error
        return parse_connections(
            output=output,
            session_ids={
                number: candidate.session_id
                for number, candidate in enumerate(candidates, start=1)
            },
            max_found=CONNECTIONS_MAX_FOUND,
        )
