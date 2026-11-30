from typing import Annotated

from app.core.config import ALLOWED_DOMAIN, TASKS_SERVICE_ACCOUNT
from app.core.exceptions import BoardException
from app.core.identity import GoogleIdentity
from app.core.types import Teammate
from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

bearer = HTTPBearer()


def verify_teammate(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(bearer)],
) -> Teammate:
    identity = request.app.state.teammate_verifier.verify(
        credentials.credentials
    )
    check_teammate(identity=identity, allowed_domain=ALLOWED_DOMAIN)
    return Teammate(email=identity.email)


def verify_task_caller(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(bearer)],
) -> None:
    identity = request.app.state.task_verifier.verify(credentials.credentials)
    if identity.email != TASKS_SERVICE_ACCOUNT.lower():
        raise BoardException(
            message="Only the task queue can call this route",
            status_code=403,
        )


def check_teammate(identity: GoogleIdentity, allowed_domain: str) -> None:
    if not identity.email_verified:
        raise BoardException(
            message="The Google account email is not verified",
            status_code=403,
        )
    if identity.hosted_domain != allowed_domain:
        raise BoardException(
            message=f"Only {allowed_domain} Google Workspace accounts "
            "can use this board",
            status_code=403,
        )
