import base64
import json
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path

import httpx
from agent_board.core.settings import (
    BOARD_URL,
    GCLOUD_TIMEOUT_SECONDS,
    REQUEST_TIMEOUT_SECONDS,
    TOKEN_FILE,
    TOKEN_REFRESH_MARGIN_SECONDS,
)

type JsonValue = str | int | bool


class BoardClientException(Exception):
    def __init__(self, message: str):
        self.message = message
        super().__init__(self.message)


@dataclass(frozen=True)
class IdentityToken:
    token: str
    expires_at: float


def post_to_board(path: str, body: dict[str, JsonValue]) -> dict[str, object]:
    return request_board(method="POST", path=path, body=body, params={})


def get_from_board(path: str, params: dict[str, str]) -> dict[str, object]:
    return request_board(method="GET", path=path, body=None, params=params)


def request_board(
    method: str,
    path: str,
    body: dict[str, JsonValue] | None,
    params: dict[str, str],
) -> dict[str, object]:
    url = board_url()
    try:
        response = httpx.request(
            method,
            f"{url}{path}",
            json=body,
            params=params,
            headers=auth_headers(),
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
    except httpx.HTTPError as error:
        raise BoardClientException(
            message=f"Could not reach the board at {url}: {error}"
        ) from error
    return read_response(response=response)


def read_text(body: dict[str, object]) -> str:
    text = body.get("text")
    if not isinstance(text, str):
        raise BoardClientException(message="The board returned no text")
    return text


def board_url() -> str:
    if "REPLACE-ME" in BOARD_URL:
        raise BoardClientException(
            message="The agent board URL is not set. Deploy the server, then "
            "run `make set-board-url URL=...` and push the plugin."
        )
    return BOARD_URL


def auth_headers() -> dict[str, str]:
    return {"Authorization": f"Bearer {fetch_identity_token()}"}


def read_response(response: httpx.Response) -> dict[str, object]:
    if response.is_success:
        body = response.json()
        if not isinstance(body, dict):
            raise BoardClientException(message="The board returned bad JSON")
        return body
    try:
        message = response.json().get("message") or response.text
    except ValueError:
        message = response.text
    raise BoardClientException(
        message=f"The board refused the request ({response.status_code}): "
        f"{message}"
    )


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
