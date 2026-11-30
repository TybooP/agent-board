import hashlib
import hmac

from app.core.exceptions import BoardException


def verify_slack_signature(
    signing_secret: str,
    timestamp: str,
    body: bytes,
    signature: str,
    now: float,
    max_age_seconds: int,
) -> None:
    if not timestamp.isdigit() or abs(now - int(timestamp)) > max_age_seconds:
        raise BoardException(
            message="The Slack request is too old", status_code=401
        )
    base = b"v0:" + timestamp.encode() + b":" + body
    expected = (
        "v0="
        + hmac.new(signing_secret.encode(), base, hashlib.sha256).hexdigest()
    )
    if not hmac.compare_digest(expected, signature):
        raise BoardException(
            message="The Slack signature is not valid", status_code=401
        )
