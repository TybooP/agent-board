import base64
import json
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path

from agent_board.core.exceptions import BoardClientException
from agent_board.core.settings import (
    GCLOUD_TIMEOUT_SECONDS,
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
    token = request_token_from_gcloud()
    write_cached_token(
        path=TOKEN_FILE,
        identity=IdentityToken(token=token, expires_at=token_expiry(token)),
    )
    return token


def request_token_from_gcloud() -> str:
    try:
        completed = subprocess.run(
            ["gcloud", "auth", "print-identity-token"],
            capture_output=True,
            text=True,
            check=True,
            timeout=GCLOUD_TIMEOUT_SECONDS,
        )
    except FileNotFoundError as error:
        raise BoardClientException(
            message="The agent board needs the gcloud CLI. Install it, then "
            "run `gcloud auth login` with your work Google account."
        ) from error
    except subprocess.CalledProcessError as error:
        raise BoardClientException(
            message="gcloud could not give an identity token. Run "
            f"`gcloud auth login` with your work Google account. "
            f"gcloud said: {error.stderr.strip()}"
        ) from error
    return completed.stdout.strip()


def token_expiry(token: str) -> float:
    parts = token.split(".")
    if len(parts) != 3:
        raise BoardClientException(message="gcloud gave a malformed token")
    padded = parts[1] + "=" * (-len(parts[1]) % 4)
    claims = json.loads(base64.urlsafe_b64decode(padded))
    expiry = claims.get("exp") if isinstance(claims, dict) else None
    if not isinstance(expiry, int):
        raise BoardClientException(message="The gcloud token has no expiry")
    return float(expiry)


def read_cached_token(path: Path) -> IdentityToken | None:
    if not path.exists():
        return None
    try:
        content = json.loads(path.read_text())
    except json.JSONDecodeError:
        return None
    if not isinstance(content, dict):
        return None
    token = content.get("token")
    expires_at = content.get("expires_at")
    if not isinstance(token, str) or not isinstance(expires_at, float):
        return None
    return IdentityToken(token=token, expires_at=expires_at)


def write_cached_token(path: Path, identity: IdentityToken) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.touch(mode=0o600, exist_ok=True)
    path.write_text(
        json.dumps({"token": identity.token, "expires_at": identity.expires_at})
    )
