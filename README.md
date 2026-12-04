# Autonomous Merchant AI

An open-source AI operations assistant for small merchants.
Ask it about sales, orders, products and customers in plain language.
An agent plans the work, calls tools over your data and answers with real numbers.

It runs on hosted models (OpenAI) or on your own self-hosted model (Ollama, vLLM, LM Studio, TGI, llama.cpp), chosen per task in one YAML file.

```text
You:   How were sales in the last 7 days? And my top 3 products?
Agent: -> sales_summary(2026-11-28, 2026-12-04)
       -> top_products(2026-11-28, 2026-12-04, limit=3)
       Revenue was 1089.00 USD from 15 orders (average 72.60).
       Top products: Pour-over Kit (234.00), Travel Tumbler (208.00), Espresso Beans 1kg (168.00).
```

## Features

- **Agent with tools**: sales summary, top products, order lookup, catalog search and update, customer search, customer message drafts.
- **Model provider layer**: one provider per vendor or endpoint, one small interface per capability (LLM, vision, embeddings), routes picked by config.
- **Any OpenAI-compatible server**: point `base_url` at your own model, no code change.
- **Per-route models**: a cheap model can pick tools while a strong model writes answers.
- **Streaming**: server-sent events with text, tool calls and tool results as they happen.
- **Conversation memory** that never splits a tool call from its result.
- **Observability**: JSON logs with request ids, token and cost counters per model route.
- **Offline demo**: a deterministic fake model and seeded SQLite data, no API key needed.
- **Minimal web chat** at `/`, a single static page.

## Architecture

```mermaid
flowchart LR
    UI[Web chat / HTTP client] -->|POST /v1/chat, /v1/chat/stream| API[api]
    API --> Agent[agent loop]
    Agent -->|llm.router: pick tools| Hub[providers.ModelHub]
    Agent -->|llm.default: answer + tool calls| Hub
    Agent --> Tools[tools.ToolRegistry]
    Agent --> Memory[memory]
    Tools --> Repo[data.MerchantRepository]
    Repo --> SQLite[(SQLite)]
    Hub --> OpenAI[openai provider]
    Hub --> Compat[openai_compatible provider]
    Hub --> Fake[fake provider]
    Compat --> SelfHosted[Ollama / vLLM / LM Studio / TGI]
```

The agent only sees normalized types (`Message`, `ToolCall`, `ChatResponse`, ...).
Vendor wire formats stay inside each provider package.

```text
src/autonomous_merchant_ai/
  api/            FastAPI app factory, routes, request schemas, request-id middleware, static UI
  agent/          the agent loop, the optional tool planner, all prompts, streamed event types
  tools/          one file per tool, plus base class and registry
  providers/
    types.py      normalized messages, content parts (text, image), tool calls, usage
    base.py       ModelProvider: one vendor or endpoint, declares its capabilities
    capabilities/ one interface per capability: llm.py, vision.py, embeddings.py
    openai/       OpenAI provider: one file per capability, plus wire-format mapping
    openai_compatible/  self-hosted servers that speak the OpenAI API
    fake/         deterministic offline provider for tests and demos
    registry.py   provider type name -> class
    hub.py        builds providers from config, serves capability objects by route
    metering.py   logs every model call and feeds the usage counters
  data/           entities, the repository contract, SQLite adapter, demo seed
  memory/         conversation store
  config/         settings schema and YAML loader with env expansion
  observability/  JSON logging, usage and cost counters
configs/          ready-to-use config files
docs/adr/         architecture decision records
```

## Quickstart

You need [uv](https://docs.astral.sh/uv/).
It installs the right Python (3.12) for you.

### 1. Offline demo (no API key)

```bash
uv sync
uv run uvicorn --factory autonomous_merchant_ai.api.app:create_app --reload
```

Open http://localhost:8000.
The fake model only echoes your message, but the whole stack (API, agent, memory, data) runs.

### 2. With OpenAI

```bash
export OPENAI_API_KEY=sk-...
export AMAI_CONFIG=configs/openai.yaml
uv run uvicorn --factory autonomous_merchant_ai.api.app:create_app
```

### 3. With your own model

Any server with an OpenAI-compatible `/v1/chat/completions` endpoint works.
Pick a model that supports tool calling.

```bash
# Ollama
ollama pull qwen2.5:7b
export LOCAL_MODEL_BASE_URL=http://localhost:11434/v1 LOCAL_MODEL=qwen2.5:7b

# or vLLM
# vllm serve Qwen/Qwen2.5-7B-Instruct --enable-auto-tool-choice --tool-call-parser hermes
# export LOCAL_MODEL_BASE_URL=http://localhost:8000/v1 LOCAL_MODEL=Qwen/Qwen2.5-7B-Instruct

export AMAI_CONFIG=configs/self-hosted.yaml
uv run uvicorn --factory autonomous_merchant_ai.api.app:create_app --port 8080
```

`configs/hybrid.yaml` mixes both: a local model picks tools, OpenAI writes the answers.

### 4. With Docker

```bash
docker compose up --build                                   # offline demo
AMAI_CONFIG=configs/openai.yaml OPENAI_API_KEY=sk-... docker compose up --build

# bundled Ollama
AMAI_CONFIG=configs/self-hosted.yaml docker compose --profile self-hosted up --build
docker compose exec ollama ollama pull qwen2.5:7b
```

## API

| Method | Path | What it does |
| --- | --- | --- |
| `POST` | `/v1/chat` | Run one agent turn, return the answer and the tool calls made. |
| `POST` | `/v1/chat/stream` | Same, as server-sent events: `text_delta`, `tool_call`, `tool_result`, then `done` or `error`. |
| `GET` | `/v1/usage` | Requests, tokens and estimated cost per model route since startup. |
| `GET` | `/healthz` | Liveness check. |
| `GET` | `/docs` | OpenAPI docs. |

```bash
curl -s localhost:8000/v1/chat -H 'content-type: application/json' \
  -d '{"message": "Which 3 products have the lowest stock?"}'
```

Send the returned `conversation_id` with the next message to continue the conversation.
Every response carries an `X-Request-ID` header, which also appears in the logs.

## Configuration

One YAML file, chosen with `AMAI_CONFIG` (default `configs/fake.yaml`).
Values can reference environment variables as `${NAME}` or `${NAME:-default}`.
Secrets stay in the environment; see `.env.example`.

```yaml
providers:            # who serves models, and how to reach them
  openai:
    type: openai
    api_key: ${OPENAI_API_KEY}
    timeout_s: 60
    max_retries: 3    # exponential backoff with jitter
  local:
    type: openai_compatible
    base_url: ${LOCAL_MODEL_BASE_URL:-http://localhost:11434/v1}

models:               # capability -> route name -> provider + model
  llm:
    default: { provider: openai, model: gpt-4.1, params: { temperature: 0.2 } }
    router:  { provider: local, model: "qwen2.5:7b" }   # optional tool picker
  vision:
    default: { provider: openai, model: gpt-4.1-mini }
  embeddings:
    default: { provider: local, model: nomic-embed-text }
```

- `params` are passed to the model as-is, so each route can use its own generation settings.
- `pricing: { input_per_1m, output_per_1m }` on a route turns token counts into cost estimates.
- Mistakes fail at startup with a clear message: a missing env var, an unknown provider, or a route whose provider lacks the capability.

## Extending

### Add a model provider

A provider is one package plus one registry line.
Example for a vendor with its own SDK:

```python
# src/autonomous_merchant_ai/providers/acme/provider.py
class AcmeProvider(ModelProvider):
    capabilities = frozenset({Capability.LLM})

    def __init__(self, name: str, config: ProviderConfig) -> None:
        super().__init__(name, config)
        self.client = acme.AsyncClient(api_key=..., timeout=config.timeout_s)

    def llm(self, model: str, params: dict[str, Any]) -> LLM:
        return AcmeLLM(self.client, model, params)  # in providers/acme/llm.py
```

```python
# src/autonomous_merchant_ai/providers/registry.py
PROVIDER_TYPES = {..., "acme": AcmeProvider}
```

`AcmeLLM.stream()` converts normalized messages to the vendor format, yields `TextDelta`s and ends with one `StreamEnd`.
Copy `providers/openai/` as a template, and test the mapping against a mocked HTTP transport like `tests/test_openai_provider.py`.
If the vendor speaks the OpenAI API, you need no code at all: use `type: openai_compatible`.

### Add a model capability

Speech-to-text, text-to-speech and image generation are planned extension points.
To add one: a `Capability` member in `providers/types.py`, an interface in `providers/capabilities/`, a default method on `ModelProvider` that raises, a metering wrapper and accessor in the hub, and implementations in the providers that support it.
The agent does not change.

### Add a tool

Create one file in `tools/` with a pydantic params model and a `Tool` subclass, then add it to `default_registry()`.
The params model is both the JSON Schema the model sees and the validation of the arguments it sends.
Invalid arguments and `ToolInputError`s go back to the model as error results, so it can correct itself.

### Use your own database

Implement the `MerchantRepository` protocol in `data/repository.py` (for example on Postgres or your shop platform's API) and build it in `api/app.py`.
Tools only depend on the protocol.

## Development

```bash
uv sync
uv run ruff format . && uv run ruff check .
uv run mypy
uv run pytest
```

Tests use the fake provider and a mocked HTTP transport, so they never call a paid API.
See [CONTRIBUTING.md](CONTRIBUTING.md) and the [architecture decision records](docs/adr/README.md).

## License

[MIT](LICENSE)
