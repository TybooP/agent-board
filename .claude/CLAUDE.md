# CLAUDE.md

These are the Python conventions for this repository.

## Layout

- `server/` is the board service on Cloud Run. It mirrors the engine service skeleton: `run.py`, `app/core`, `app/db`, `app/endpoints`, `app/models`, an orchestration folder (`app/answering`, `app/board`), `app/notify` and `app/utils`. Services have no `__init__.py` files.
- `plugin/` is the Claude Code plugin. `plugin/src/agent_board` is a package, so it has `__init__.py` files.
- `scripts/deploy.sh` sets up GCP and deploys. It skips what already exists, so it runs on every deploy.

## Tools

- Use `uv` for everything: `uv add`, `uv sync`, `uv run`. Never use `pip` or bare `python`.
- `make lint` runs `ruff check`, `ruff format --check` and `ty check`.

## Code rules

- Every LLM call is one `<Purpose>Model` class in `app/models/`, with classmethods only, prompts as UPPER_SNAKE constants, a pure `render` method and one `generate` method with the `retry` decorator. Nothing outside `app/models/` calls an LLM client.
- Endpoint modules contain only endpoint functions. Put other logic in orchestration or `utils` modules.
- External clients are built in the `run.py` lifespan and injected with `Depends`.
- Use `fetch_` for functions that query the database.
- No code comments, no nested functions, no `Any` (except in `utils/retry.py`), no `cast()`, no `getattr()`, no TypedDicts, no abbreviated names.
- Frozen dataclasses for structured data. At most 5 methods for each class and 60 lines for each function.
- Prefer keyword arguments, early returns and explicit failure over silent defaults.
- Never commit secrets. Configuration comes from environment variables, and deployed secrets come from Secret Manager.
