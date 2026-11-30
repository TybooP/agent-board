.PHONY: setup secrets deploy set-board-url dev lint test

setup:
	PROJECT=$(PROJECT) REGION=$(REGION) ./scripts/setup.sh

secrets:
	PROJECT=$(PROJECT) NOTIFIER=$(NOTIFIER) ANTHROPIC_SECRET=$(ANTHROPIC_SECRET) \
		./scripts/set-secrets.sh

deploy:
	PROJECT=$(PROJECT) REGION=$(REGION) ALLOWED_DOMAIN=$(ALLOWED_DOMAIN) \
		NOTIFIER=$(NOTIFIER) SLACK_MIRROR_CHANNEL=$(SLACK_MIRROR_CHANNEL) \
		ANTHROPIC_SECRET=$(ANTHROPIC_SECRET) ./scripts/deploy.sh

set-board-url:
	@test -n "$(URL)" || (echo "Usage: make set-board-url URL=https://..." && exit 1)
	sed -i.bak 's|^DEPLOYED_BOARD_URL = .*|DEPLOYED_BOARD_URL = "$(URL)"|' \
		plugin/src/agent_board/core/settings.py
	rm plugin/src/agent_board/core/settings.py.bak
	@grep DEPLOYED_BOARD_URL plugin/src/agent_board/core/settings.py

dev:
	uv run --directory server uvicorn run:app --reload --port 8080

lint:
	uv run ruff check .
	uv run ruff format --check .
	uv run ty check

test:
	uv run pytest
