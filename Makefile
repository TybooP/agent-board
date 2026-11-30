.PHONY: deploy dev lint

deploy:
	./scripts/deploy.sh

dev:
	uv run --directory server uvicorn run:app --reload --port 8080

lint:
	uv run ruff check .
	uv run ruff format --check .
	uv run ty check
