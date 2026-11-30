import hashlib
import hmac
from uuid import UUID

from app.core.config import LINK_SECRET, SERVICE_URL


def sign_question(question_id: UUID, secret: str) -> str:
    return hmac.new(
        secret.encode(), str(question_id).encode(), hashlib.sha256
    ).hexdigest()[:32]


def question_link(question_id: UUID, secret: str, base_url: str) -> str:
    signature = sign_question(question_id=question_id, secret=secret)
    return f"{base_url}/q/{question_id}?key={signature}"


def link_is_valid(question_id: UUID, key: str, secret: str) -> bool:
    return hmac.compare_digest(
        sign_question(question_id=question_id, secret=secret), key
    )


def details_link(question_id: UUID) -> str:
    return question_link(
        question_id=question_id, secret=LINK_SECRET, base_url=SERVICE_URL
    )
