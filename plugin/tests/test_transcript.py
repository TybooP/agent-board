import json
from pathlib import Path

from agent_board.core.transcript import read_transcript_tail


def write_transcript(path: Path, entries: list[dict[str, object]]) -> None:
    path.write_text("\n".join(json.dumps(entry) for entry in entries))


def test_reads_user_and_assistant_text_only(tmp_path: Path) -> None:
    transcript = tmp_path / "transcript.jsonl"
    write_transcript(
        path=transcript,
        entries=[
            {"type": "user", "message": {"content": "Fix the retry bug"}},
            {
                "type": "assistant",
                "message": {
                    "content": [
                        {"type": "text", "text": "Looking at the scheduler"},
                        {"type": "tool_use", "name": "Read", "input": {}},
                    ]
                },
            },
            {"type": "summary", "summary": "ignored"},
        ],
    )
    text = read_transcript_tail(path=transcript, max_characters=1000)
    assert text == (
        "USER: Fix the retry bug\n\nASSISTANT: Looking at the scheduler"
    )


def test_keeps_only_the_latest_turns(tmp_path: Path) -> None:
    transcript = tmp_path / "transcript.jsonl"
    write_transcript(
        path=transcript,
        entries=[
            {"type": "user", "message": {"content": "first " * 50}},
            {"type": "user", "message": {"content": "latest"}},
        ],
    )
    assert read_transcript_tail(path=transcript, max_characters=50) == (
        "USER: latest"
    )


def test_missing_transcript_is_empty(tmp_path: Path) -> None:
    assert read_transcript_tail(path=tmp_path / "none", max_characters=10) == ""
