import base64
import json
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

from agent_board.core.exceptions import BoardClientException
from agent_board.core.google_sign_in import (
    refresh_identity_token,
    sign_in_with_browser,
)
from agent_board.core.settings import (
    GCLOUD_TIMEOUT_SECONDS,
    GOOGLE_OAUTH_CLIENT_ID,
    SIGN_IN_FILE,
    TOKEN_FILE,
    TOKEN_REFRESH_MARGIN_SECONDS,
)


@dataclass(frozen=True)
class IdentityToken:
    token: str
    expires_at: float


def fetch_identity_token() -> str:
    cached = read_cached_token(path=TOKEN_FILE)
    if (
        cached is not None
        and cached.expires_at - TOKEN_REFRESH_MARGIN_SECONDS > time.time()
    ):
        return cached.token
    token = request_new_token()
    write_private_json(
        path=TOKEN_FILE,
        content={"token": token, "expires_at": token_expiry(token)},
    )
    return token


def request_new_token() -> str:
    refresh_token = read_refresh_token(path=SIGN_IN_FILE)
    if refresh_token:
        return refresh_identity_token(refresh_token=refresh_token)
    gcloud_token = request_token_from_gcloud()
    if gcloud_token:
        return gcloud_token
    if not GOOGLE_OAUTH_CLIENT_ID:
        raise BoardClientException(
            message="Sign in with `gcloud auth login` using your work Google "
            "account, or set AGENT_BOARD_KEY from `agent-board-key`."
        )
    print(
        "Agent board: opening your browser to sign in with your work Google "
        "account.",
        file=sys.stderr,
    )
    tokens = sign_in_with_browser()
    write_private_json(
        path=SIGN_IN_FILE, content={"refresh_token": tokens.refresh_token}
    )
    return tokens.id_token


def request_token_from_gcloud() -> str:
    try:
        completed = subprocess.run(
            ["gcloud", "auth", "print-identity-token"],
            capture_output=True,
            text=True,
            timeout=GCLOUD_TIMEOUT_SECONDS,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return ""
    return completed.stdout.strip() if completed.returncode == 0 else ""


def token_expiry(token: str) -> float:
    parts = token.split(".")
    if len(parts) != 3:
        raise BoardClientException(message="The identity token is malformed")
    padded = parts[1] + "=" * (-len(parts[1]) % 4)
    claims = json.loads(base64.urlsafe_b64decode(padded))
    expiry = claims.get("exp") if isinstance(claims, dict) else None
    if not isinstance(expiry, int):
        raise BoardClientException(message="The identity token has no expiry")
    return float(expiry)


def read_cached_token(path: Path) -> IdentityToken | None:
    content = read_json(path=path)
    token = content.get("token")
    expires_at = content.get("expires_at")
    if not isinstance(token, str) or not isinstance(expires_at, float):
        return None
    return IdentityToken(token=token, expires_at=expires_at)


def read_refresh_token(path: Path) -> str:
    refresh_token = read_json(path=path).get("refresh_token")
    return refresh_token if isinstance(refresh_token, str) else ""


def read_json(path: Path) -> dict[str, object]:
    if not path.is_file():
        return {}
    try:
        content = json.loads(path.read_text())
    except json.JSONDecodeError:
        return {}
    return content if isinstance(content, dict) else {}


def write_private_json(path: Path, content: dict[str, str | float]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.touch(mode=0o600, exist_ok=True)
    path.chmod(0o600)
    path.write_text(json.dumps(content))
