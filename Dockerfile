FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:0.13.13 /uv /bin/uv

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Dependencies first, so code changes do not reinstall them.
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project

COPY README.md LICENSE ./
COPY src ./src
COPY configs ./configs
RUN uv sync --locked --no-dev

RUN useradd --create-home --uid 10001 app
USER app

ENV PATH="/app/.venv/bin:$PATH" \
    AMAI_CONFIG=configs/fake.yaml
EXPOSE 8000
CMD ["uvicorn", "--factory", "autonomous_merchant_ai.api.app:create_app", "--host", "0.0.0.0", "--port", "8000"]
