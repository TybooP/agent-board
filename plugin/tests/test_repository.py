import pytest
from agent_board.core.repository import normalize_remote


@pytest.mark.parametrize(
    "remote",
    [
        "git@github.com:Acme/Engine.git",
        "https://github.com/acme/engine.git",
        "https://github.com/acme/engine",
        "ssh://git@github.com/acme/engine.git",
        "https://token@github.com/acme/engine.git",
    ],
)
def test_remotes_normalize_to_one_name(remote: str) -> None:
    assert normalize_remote(remote=remote) == "github.com/acme/engine"
