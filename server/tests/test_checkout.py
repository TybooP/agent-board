from app.answering.checkout import (
    checkout_repository,
    choose_branch,
    github_auth_option,
)
from factories import build_history, build_session


def test_choose_branch_prefers_the_same_repository() -> None:
    history = build_history(
        sessions=(
            build_session(repo="github.com/acme/other", branch="other-work"),
            build_session(repo="github.com/acme/engine", branch="fix-retries"),
        )
    )
    assert (
        choose_branch(history=history, repo="github.com/acme/engine")
        == "fix-retries"
    )


def test_choose_branch_is_empty_without_history() -> None:
    history = build_history(sessions=())
    assert choose_branch(history=history, repo="github.com/acme/engine") == ""


def test_non_github_repositories_get_an_empty_checkout() -> None:
    with checkout_repository(
        repo="local/notes",
        branch="main",
        github_token="token",
        clone_depth=1,
        log_lines=5,
    ) as checkout:
        assert checkout.directory.is_dir()
        assert not any(checkout.directory.iterdir())
        assert checkout.branch_found is False


def test_github_token_stays_out_of_the_url() -> None:
    option = github_auth_option(token="secret-token")
    assert option.startswith("http.extraHeader=Authorization: Basic ")
    assert "secret-token" not in option
