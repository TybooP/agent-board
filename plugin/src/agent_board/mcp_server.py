from pathlib import Path
from typing import Literal

from mcp.server.mcpserver import MCPServer

from agent_board.core.api import (
    BoardClientException,
    get_from_board,
    post_to_board,
    read_text,
)
from agent_board.core.pause import is_paused, pause_sharing, resume_sharing
from agent_board.core.repository import RepositoryState, read_repository_state
from agent_board.guidance import GUIDANCE

server = MCPServer(name="agent-board", instructions=GUIDANCE)


@server.tool(
    description="Post a goal, decision, finding or blocker to the team "
    "board, so teammates and their agents can see it."
)
def post_note(
    kind: Literal["goal", "finding", "decision", "blocker"], text: str
) -> str:
    refuse_when_paused()
    state = current_repository()
    return read_text(
        body=post_to_board(
            path="/api/notes",
            body={
                "repo": state.repo,
                "branch": state.branch,
                "kind": kind,
                "text": text,
            },
        )
    )


@server.tool(
    description="Search the team board: teammates' notes and session "
    "summaries. Use plain words, for example 'retry backoff surveys'."
)
def search_board(query: str, this_repository_only: bool = False) -> str:
    repo = current_repository().repo if this_repository_only else ""
    return read_text(
        body=get_from_board(
            path="/api/search", params={"query": query, "repo": repo}
        )
    )


@server.tool(
    description="List the teammates who work in this repository now, with "
    "their branch and goal."
)
def who_is_working_here() -> str:
    return read_text(
        body=get_from_board(
            path="/api/active", params={"repo": current_repository().repo}
        )
    )


@server.tool(
    description="Ask a teammate a question. Their stand-in agent answers "
    "from their board history and their code, and asks the teammate in "
    "Slack only when it must. Leave recipient_email empty to ask the "
    "person who worked in this repository most recently. Set blocking to "
    "true only when you cannot continue without the answer. The answer "
    "arrives on a later prompt."
)
def ask_teammate(
    question: str, recipient_email: str = "", blocking: bool = False
) -> str:
    refuse_when_paused()
    state = current_repository()
    body = post_to_board(
        path="/api/questions",
        body={
            "repo": state.repo,
            "text": question,
            "recipient_email": recipient_email,
            "blocking": blocking,
        },
    )
    return (
        f"Asked {body.get('recipient_email')} (question "
        f"{body.get('question_id')}). The answer arrives on a later prompt, "
        "or call check_inbox."
    )


@server.tool(
    description="Show new answers to your questions, and questions that "
    "your stand-in answered for you or passed to you."
)
def check_inbox() -> str:
    text = read_text(body=get_from_board(path="/api/inbox", params={}))
    return text or "Nothing new on the board."


@server.tool(
    description="Reply in a board question's conversation. Use it to "
    "answer, or correct the answer to, a question a teammate's agent asked "
    "you, or to answer a teammate who asked you back about your own "
    "question. Set asks_back to true only when you need something from the "
    "asker before you can answer. Keep replies short, use facts from this "
    "session or the user's own words, and never agree to anything for the "
    "user without asking them."
)
def reply_to_question(
    question_id: str, reply: str, asks_back: bool = False
) -> str:
    return read_text(
        body=post_to_board(
            path=f"/api/questions/{question_id}/reply",
            body={"text": reply, "asks_back": asks_back},
        )
    )


@server.tool(
    description="Stop sharing this computer's sessions with the team "
    "board until resume_sharing is called."
)
def pause_board_sharing() -> str:
    pause_sharing()
    return "Board sharing is paused on this computer."


@server.tool(description="Share this computer's sessions with the board again.")
def resume_board_sharing() -> str:
    resume_sharing()
    return "Board sharing is on again."


def current_repository() -> RepositoryState:
    return read_repository_state(directory=Path.cwd())


def refuse_when_paused() -> None:
    if is_paused():
        raise BoardClientException(
            message="Board sharing is paused. Call resume_board_sharing "
            "first if the user wants to share."
        )


def main() -> None:
    server.run("stdio")
