import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

from agent_board.core.settings import UNCOMMITTED_MAX_CHARACTERS

REMOTE_PATTERN = re.compile(
    r"^(?:[a-z+]+://)?(?:[^@/]+@)?(?P<host>[^:/]+)[:/](?P<path>.+?)(?:\.git)?/?$"
)


@dataclass(frozen=True)
class RepositoryState:
    repo: str
    branch: str
    head_commit: str
    uncommitted: str


def read_repository_state(directory: Path) -> RepositoryState:
    remote = run_git(arguments=["remote", "get-url", "origin"], cwd=directory)
    if not remote:
        top_level = run_git(
            arguments=["rev-parse", "--show-toplevel"], cwd=directory
        )
        name = Path(top_level).name if top_level else directory.name
        return RepositoryState(
            repo=f"local/{name}", branch="", head_commit="", uncommitted=""
        )
    return RepositoryState(
        repo=normalize_remote(remote=remote),
        branch=run_git(
            arguments=["rev-parse", "--abbrev-ref", "HEAD"], cwd=directory
        ),
        head_commit=run_git(
            arguments=["rev-parse", "--short", "HEAD"], cwd=directory
        ),
        uncommitted=run_git(
            arguments=["diff", "HEAD", "--stat"], cwd=directory
        )[:UNCOMMITTED_MAX_CHARACTERS],
    )


def normalize_remote(remote: str) -> str:
    match = REMOTE_PATTERN.match(remote.strip())
    if match is None:
        return remote.strip()
    return f"{match.group('host')}/{match.group('path')}".lower()


def run_git(arguments: list[str], cwd: Path) -> str:
    try:
        completed = subprocess.run(
            ["git", *arguments],
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=10,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return ""
    if completed.returncode != 0:
        return ""
    return completed.stdout.strip()
