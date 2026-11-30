import pytest
from app.core.auth import check_teammate
from app.core.exceptions import BoardException
from app.core.identity import GoogleIdentity, parse_identity


def build_identity(hosted_domain: str, email_verified: bool) -> GoogleIdentity:
    return GoogleIdentity(
        email="alice@example.com",
        email_verified=email_verified,
        hosted_domain=hosted_domain,
        expires_at=0.0,
    )


def test_teammate_in_domain_passes() -> None:
    check_teammate(
        identity=build_identity(
            hosted_domain="example.com", email_verified=True
        ),
        allowed_domain="example.com",
    )


@pytest.mark.parametrize(
    ("hosted_domain", "email_verified"),
    [("other.com", True), ("", True), ("example.com", False)],
)
def test_outsiders_fail(hosted_domain: str, email_verified: bool) -> None:
    with pytest.raises(BoardException):
        check_teammate(
            identity=build_identity(
                hosted_domain=hosted_domain, email_verified=email_verified
            ),
            allowed_domain="example.com",
        )


def test_parse_identity_lowercases_email() -> None:
    identity = parse_identity(
        claims={
            "email": "Alice@Example.com",
            "email_verified": True,
            "hd": "example.com",
            "exp": 1_800_000_000,
        }
    )
    assert identity.email == "alice@example.com"
    assert identity.hosted_domain == "example.com"


def test_parse_identity_needs_email() -> None:
    with pytest.raises(BoardException):
        parse_identity(claims={"exp": 1_800_000_000})
