from agent_board.core.settings import PAUSE_FILE


def is_paused() -> bool:
    return PAUSE_FILE.exists()
