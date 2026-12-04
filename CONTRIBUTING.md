# Contributing

Thanks for helping.
Keep changes small, focused and tested.

## Setup

```bash
uv sync
```

## Before you open a pull request

```bash
uv run ruff format .
uv run ruff check .
uv run mypy
uv run pytest
```

CI runs the same checks and builds the Docker image.

## Guidelines

- One responsibility per file. Put a new tool, provider or capability where [docs/extending.md](docs/extending.md) says.
- Keep vendor details inside `providers/<vendor>/`. The agent and tools only use the normalized types.
- Tests must not call paid APIs. Use the fake provider or a mocked HTTP transport.
- Never commit secrets. Configs reference environment variables; `.env` is ignored.
- Record significant design decisions as an ADR in `docs/adr/`.
