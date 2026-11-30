import json
from pathlib import Path


def read_transcript_tail(path: Path, max_characters: int) -> str:
    if not path.is_file():
        return ""
    turns = [
        turn
        for line in path.read_text().splitlines()
        if (turn := render_line(line=line))
    ]
    tail: list[str] = []
    length = 0
    for turn in reversed(turns):
        if length + len(turn) > max_characters:
            break
        tail.append(turn)
        length += len(turn)
    return "\n\n".join(reversed(tail))


def render_line(line: str) -> str:
    try:
        entry = json.loads(line)
    except json.JSONDecodeError:
        return ""
    if not isinstance(entry, dict) or entry.get("type") not in (
        "user",
        "assistant",
    ):
        return ""
    message = entry.get("message")
    if not isinstance(message, dict):
        return ""
    text = render_content(content=message.get("content"))
    return f"{entry['type'].upper()}: {text}" if text else ""


def render_content(content: object) -> str:
    if isinstance(content, str):
        return content.strip()
    if not isinstance(content, list):
        return ""
    texts = [
        block["text"].strip()
        for block in content
        if isinstance(block, dict)
        and block.get("type") == "text"
        and isinstance(block.get("text"), str)
    ]
    return "\n".join(text for text in texts if text)
