import json
import sys
from dataclasses import dataclass
from pathlib import Path

from agent_board.core.api import (
    BoardClientException,
    JsonValue,
    get_from_board,
    post_to_board,
    read_text,
)
from agent_board.core.pause import is_paused
from agent_board.core.repository import RepositoryState, read_repository_state
from agent_board.core.settings import TRANSCRIPT_TAIL_MAX_CHARACTERS
from agent_board.core.transcript import read_transcript_tail
from agent_board.guidance import GUIDANCE, PAUSED_NOTICE


@dataclass(frozen=True)
class HookInput:
    session_id: str
    cwd: Path
    transcript_path: Path


def main() -> None:
    event = sys.argv[1] if len(sys.argv) > 1 else ""
    hook_input = read_hook_input(text=sys.stdin.read())
    try:
        match event:
            case "session-start":
                on_session_start(hook_input=hook_input)
            case "user-prompt-submit":
                on_user_prompt_submit()
            case "stop":
                on_stop(hook_input=hook_input)
            case "session-end":
                on_session_end(hook_input=hook_input)
            case _:
                raise BoardClientException(message=f"Unknown hook {event}")
    except BoardClientException as error:
        print(f"Agent board: {error.message}", file=sys.stderr)
        sys.exit(1)


def read_hook_input(text: str) -> HookInput:
    payload = json.loads(text)
    session_id = payload.get("session_id")
    cwd = payload.get("cwd")
    transcript_path = payload.get("transcript_path", "")
    if not isinstance(session_id, str) or not isinstance(cwd, str):
        raise BoardClientException(message="The hook input has no session")
    return HookInput(
        session_id=session_id,
        cwd=Path(cwd),
        transcript_path=Path(transcript_path),
    )


def on_session_start(hook_input: HookInput) -> None:
    if is_paused():
        emit_context(event_name="SessionStart", text=PAUSED_NOTICE)
        return
    state = read_repository_state(directory=hook_input.cwd)
    body = post_to_board(
        path="/api/sessions/start",
        body=session_place(hook_input=hook_input, state=state),
    )
    emit_context(
        event_name="SessionStart",
        text=f"{GUIDANCE}\n\n{read_text(body=body)}",
    )


def on_user_prompt_submit() -> None:
    text = read_text(body=get_from_board(path="/api/inbox", params={}))
    if text:
        emit_context(event_name="UserPromptSubmit", text=text)


def on_stop(hook_input: HookInput) -> None:
    if is_paused():
        return
    state = read_repository_state(directory=hook_input.cwd)
    post_to_board(
        path="/api/sessions/turn",
        body={
            **session_place(hook_input=hook_input, state=state),
            "head_commit": state.head_commit,
            "uncommitted": state.uncommitted,
            "transcript_tail": read_transcript_tail(
                path=hook_input.transcript_path,
                max_characters=TRANSCRIPT_TAIL_MAX_CHARACTERS,
            ),
        },
    )


def on_session_end(hook_input: HookInput) -> None:
    if is_paused():
        return
    state = read_repository_state(directory=hook_input.cwd)
    post_to_board(
        path="/api/sessions/end",
        body=session_place(hook_input=hook_input, state=state),
    )


def session_place(
    hook_input: HookInput, state: RepositoryState
) -> dict[str, JsonValue]:
    return {
        "session_id": hook_input.session_id,
        "repo": state.repo,
        "branch": state.branch,
    }


def emit_context(event_name: str, text: str) -> None:
    print(
        json.dumps(
            {
                "hookSpecificOutput": {
                    "hookEventName": event_name,
                    "additionalContext": text,
                }
            }
        )
    )
