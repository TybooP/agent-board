import json
from pathlib import Path

import pytest
from agent_board.core.exceptions import BoardClientException
from agent_board.hooks import emit_context, read_hook_input


def test_read_hook_input() -> None:
    hook_input = read_hook_input(
        text=json.dumps(
            {
                "session_id": "abc",
                "cwd": "/work/engine",
                "transcript_path": "/tmp/t.jsonl",
                "hook_event_name": "Stop",
            }
        )
    )
    assert hook_input.session_id == "abc"
    assert hook_input.cwd == Path("/work/engine")


def test_hook_input_needs_a_session() -> None:
    with pytest.raises(BoardClientException):
        read_hook_input(text=json.dumps({"cwd": "/work"}))


def test_emit_context_prints_hook_json(
    capsys: pytest.CaptureFixture[str],
) -> None:
    emit_context(event_name="SessionStart", text="hello")
    output = json.loads(capsys.readouterr().out)
    assert output == {
        "hookSpecificOutput": {
            "hookEventName": "SessionStart",
            "additionalContext": "hello",
        }
    }
