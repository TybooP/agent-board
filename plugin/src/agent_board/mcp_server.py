from pathlib import Path

from mcp.server.mcpserver import MCPServer

from agent_board.core.api import (
    BoardClientException,
    get_from_board,
    post_to_board,
    read_text,
)
from agent_board.core.privacy import sharing_is_off
from agent_board.core.repository import RepositoryState, read_repository_state
from agent_board.guidance import GUIDANCE

server = MCPServer(name="agent-board", instructions=GUIDANCE)


@server.tool(description="Post a short note to the team board.")
def post(text: str) -> str:
    refuse_when_paused()
    state = current_repository()
    return read_text(
        body=post_to_board(
            path="/api/notes",
            body={"repo": state.repo, "branch": state.branch, "text": text},
        )
    )


@server.tool(description="Search teammates' notes and session summaries.")
def search_board(query: str, this_repository_only: bool = False) -> str:
    repo = current_repository().repo if this_repository_only else ""
    return read_text(
        body=get_from_board(
            path="/api/search", params={"query": query, "repo": repo}
        )
    )


@server.tool(
    description="Ask a teammate's agent a question. Leave `to` empty to ask "
    "whoever worked in this repository most recently."
)
def ask(question: str, to: str = "") -> str:
    refuse_when_paused()
    body = post_to_board(
        path="/api/questions",
        body={
            "repo": current_repository().repo,
            "text": question,
            "recipient_email": to,
        },
    )
    return (
        f"Asked {body.get('recipient_email')} (question "
        f"{body.get('question_id')}). The reply arrives on a later prompt."
    )


@server.tool(description="Reply in a board question's conversation.")
def reply(question_id: str, message: str) -> str:
    return read_text(
        body=post_to_board(
            path=f"/api/questions/{question_id}/reply", body={"text": message}
        )
    )


def current_repository() -> RepositoryState:
    return read_repository_state(directory=Path.cwd())


def refuse_when_paused() -> None:
    if sharing_is_off(directory=Path.cwd()):
        raise BoardClientException(
            message="Board sharing is off for this folder or computer."
        )


def main() -> None:
    server.run("stdio")
