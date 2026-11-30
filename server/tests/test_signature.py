import hashlib
import hmac

import pytest
from app.core.exceptions import BoardException
from app.notify.signature import verify_slack_signature

SECRET = "signing-secret"
BODY = b'{"type":"event_callback"}'
NOW = 1_800_000_000.0


def sign(timestamp: str, body: bytes) -> str:
    base = b"v0:" + timestamp.encode() + b":" + body
    digest = hmac.new(SECRET.encode(), base, hashlib.sha256).hexdigest()
    return f"v0={digest}"


def test_valid_signature_passes() -> None:
    timestamp = str(int(NOW))
    verify_slack_signature(
        signing_secret=SECRET,
        timestamp=timestamp,
        body=BODY,
        signature=sign(timestamp=timestamp, body=BODY),
        now=NOW,
        max_age_seconds=300,
    )


def test_tampered_body_fails() -> None:
    timestamp = str(int(NOW))
    with pytest.raises(BoardException):
        verify_slack_signature(
            signing_secret=SECRET,
            timestamp=timestamp,
            body=b"{}",
            signature=sign(timestamp=timestamp, body=BODY),
            now=NOW,
            max_age_seconds=300,
        )


def test_old_request_fails() -> None:
    timestamp = str(int(NOW) - 600)
    with pytest.raises(BoardException):
        verify_slack_signature(
            signing_secret=SECRET,
            timestamp=timestamp,
            body=BODY,
            signature=sign(timestamp=timestamp, body=BODY),
            now=NOW,
            max_age_seconds=300,
        )
