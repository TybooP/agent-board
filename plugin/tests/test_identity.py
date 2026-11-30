import base64
import json
from pathlib import Path

import pytest
from agent_board.core.exceptions import BoardClientException
from agent_board.core.identity import (
    IdentityToken,
    read_cached_token,
    token_expiry,
    write_cached_token,
)


def build_token(claims: dict[str, object]) -> str:
    payload = base64.urlsafe_b64encode(json.dumps(claims).encode()).decode()
    return f"header.{payload.rstrip('=')}.signature"


def test_token_expiry_reads_exp_claim() -> None:
    assert token_expiry(build_token(claims={"exp": 1_800_000_000})) == (
        1_800_000_000.0
    )


def test_token_without_expiry_fails() -> None:
    with pytest.raises(BoardClientException):
        token_expiry(build_token(claims={"email": "a@example.com"}))


def test_cached_token_round_trips(tmp_path: Path) -> None:
    path = tmp_path / "config" / "token.json"
    identity = IdentityToken(token="abc", expires_at=1_800_000_000.0)
    write_cached_token(path=path, identity=identity)
    assert read_cached_token(path=path) == identity
    assert path.stat().st_mode & 0o777 == 0o600


def test_corrupt_cache_is_ignored(tmp_path: Path) -> None:
    path = tmp_path / "token.json"
    path.write_text("not json")
    assert read_cached_token(path=path) is None
