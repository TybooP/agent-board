import hashlib
import hmac
import time

from app.core.types import BoardException

KEY_PREFIX = "abk_"


def sign_key_body(body: str, secret: str) -> str:
    return hmac.new(secret.encode(), body.encode(), hashlib.sha256).hexdigest()


def issue_key(email: str, secret: str, expires_at: int) -> str:
    body = f"{expires_at}.{email}"
    return f"{KEY_PREFIX}{body}.{sign_key_body(body=body, secret=secret)}"


def read_key_email(key: str, secret: str) -> str:
    body, _, signature = key.removeprefix(KEY_PREFIX).rpartition(".")
    expires_at, _, email = body.partition(".")
    if not hmac.compare_digest(
        sign_key_body(body=body, secret=secret), signature
    ):
        raise BoardException(
            message="The board key is not valid", status_code=401
        )
    if not expires_at.isdigit() or int(expires_at) < time.time():
        raise BoardException(
            message="The board key expired. Run agent-board-key on a "
            "signed-in machine for a new one.",
            status_code=401,
        )
    return email
