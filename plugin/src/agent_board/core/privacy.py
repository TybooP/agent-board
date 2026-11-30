from pathlib import Path

from agent_board.core.settings import (
    PAUSE_FILE,
    PRIVATE_FOLDER_MARKER,
    PRIVATE_SESSIONS_DIRECTORY,
)


def is_private(session_id: str, directory: Path) -> bool:
    return session_marker(session_id=session_id).exists() or sharing_is_off(
        directory=directory
    )


def sharing_is_off(directory: Path) -> bool:
    return PAUSE_FILE.exists() or any(
        (folder / PRIVATE_FOLDER_MARKER).exists()
        for folder in (directory, *directory.parents)
    )


def mark_private(session_id: str) -> None:
    marker = session_marker(session_id=session_id)
    marker.parent.mkdir(parents=True, exist_ok=True)
    marker.touch()


def mark_shared(session_id: str) -> None:
    session_marker(session_id=session_id).unlink(missing_ok=True)


def session_marker(session_id: str) -> Path:
    return PRIVATE_SESSIONS_DIRECTORY / Path(session_id).name
