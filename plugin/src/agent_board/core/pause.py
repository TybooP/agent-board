from agent_board.core.settings import PAUSE_FILE


def is_paused() -> bool:
    return PAUSE_FILE.exists()


def pause_sharing() -> None:
    PAUSE_FILE.parent.mkdir(parents=True, exist_ok=True)
    PAUSE_FILE.touch()


def resume_sharing() -> None:
    PAUSE_FILE.unlink(missing_ok=True)
