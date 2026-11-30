import time
from collections.abc import Mapping
from dataclasses import dataclass

from app.core.exceptions import BoardException
from google.auth import exceptions as google_exceptions
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token


@dataclass(frozen=True)
class GoogleIdentity:
    email: str
    email_verified: bool
    hosted_domain: str
    expires_at: float


class GoogleTokenVerifier:
    def __init__(self, audience: str, cache_size: int):
        self._audience = audience
        self._cache_size = cache_size
        self._transport = google_requests.Request()
        self._cache: dict[str, GoogleIdentity] = {}

    def verify(self, token: str) -> GoogleIdentity:
        cached = self._cache.get(token)
        if cached is not None and cached.expires_at > time.time():
            return cached
        identity = self._verify_with_google(token=token)
        if len(self._cache) >= self._cache_size:
            self._cache.clear()
        self._cache[token] = identity
        return identity

    def _verify_with_google(self, token: str) -> GoogleIdentity:
        try:
            claims = id_token.verify_token(
                token, self._transport, audience=self._audience
            )
        except (ValueError, google_exceptions.GoogleAuthError) as error:
            raise BoardException(
                message="The identity token is not valid", status_code=401
            ) from error
        return parse_identity(claims=claims)


def parse_identity(claims: Mapping[str, object]) -> GoogleIdentity:
    email = claims.get("email")
    expires_at = claims.get("exp")
    if not isinstance(email, str) or not isinstance(expires_at, int):
        raise BoardException(
            message="The identity token has no email", status_code=401
        )
    hosted_domain = claims.get("hd")
    return GoogleIdentity(
        email=email.lower(),
        email_verified=claims.get("email_verified") is True,
        hosted_domain=hosted_domain if isinstance(hosted_domain, str) else "",
        expires_at=float(expires_at),
    )
