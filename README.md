<p align="center">
  <img src="docs/assets/banner.svg" alt="Autonomous Merchant AI: ask your shop in plain language, get answers with real numbers" width="100%">
</p>

<p align="center">
  <b>An open-source AI operations assistant for small merchants.</b><br>
  Ask about sales, orders, products and customers.
  An agent plans the work, calls tools over your data and answers with real numbers.
</p>

<p align="center">
  <a href="https://github.com/Huy-Hieuu/autonomous-merchant-ai/actions/workflows/ci.yml"><img src="https://github.com/Huy-Hieuu/autonomous-merchant-ai/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI"></a>
  <img src="https://img.shields.io/badge/python-3.12%2B-3776AB?logo=python&logoColor=white" alt="Python 3.12+">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue.svg" alt="MIT license"></a>
</p>

<p align="center">
  <a href="#-quickstart">Quickstart</a> ·
  <a href="#-how-it-works">How it works</a> ·
  <a href="docs/configuration.md">Configuration</a> ·
  <a href="docs/api.md">API</a> ·
  <a href="docs/extending.md">Extending</a> ·
  <a href="docs/adr/README.md">Design decisions</a>
</p>

---

```text
You:   How were sales in the last 7 days? And my top 3 products?
Agent: -> sales_summary(2026-11-28, 2026-12-04)
       -> top_products(2026-11-28, 2026-12-04, limit=3)
       Revenue was 1089.00 USD from 15 orders (average 72.60).
       Top products: Pour-over Kit (234.00), Travel Tumbler (208.00), Espresso Beans 1kg (168.00).
```

<sub>The tool results above are real output from the seeded demo shop. The wording comes from whichever tool-calling model you connect.</sub>

## 💡 Why

A small shop owner should not need a dashboard, a SQL query or an analyst to learn how last week went.
They should be able to ask.

Autonomous Merchant AI turns that question into tool calls over the shop's data, and answers from the results instead of guessing.
It is built so you stay in control of the model:

- **Hosted or self-hosted.** Run on OpenAI, or on your own model through any OpenAI-compatible server (Ollama, vLLM, LM Studio, TGI, llama.cpp).
- **Mix and match.** Pick a model per task in one YAML file, for example a small local model to choose tools and a stronger one to write answers.
- **Safe by default.** Customer messages are saved as drafts and never sent automatically. Catalog changes happen only when you ask for them.

## ✨ Features

<table>
  <tr>
    <td width="50%" valign="top">
      <h4>🧰 Agent with tools</h4>
      Sales summary, top products, order lookup, catalog search and update, customer search, customer message drafts.
    </td>
    <td width="50%" valign="top">
      <h4>🔌 Pluggable model providers</h4>
      One provider per vendor or endpoint, one small interface per capability (LLM, vision, embeddings), routes picked by config.
    </td>
  </tr>
  <tr>
    <td valign="top">
      <h4>🏠 Bring your own model</h4>
      Point <code>base_url</code> at any OpenAI-compatible server. No code change.
    </td>
    <td valign="top">
      <h4>🧭 Per-route models</h4>
      An optional cheap router model picks which tools the main model sees, so fewer tokens and fewer wrong calls.
    </td>
  </tr>
  <tr>
    <td valign="top">
      <h4>⚡ Streaming</h4>
      Server-sent events with text, tool calls and tool results as they happen.
    </td>
    <td valign="top">
      <h4>🧠 Conversation memory</h4>
      Keeps the history of each conversation and never splits a tool call from its result.
    </td>
  </tr>
  <tr>
    <td valign="top">
      <h4>📊 Observability</h4>
      JSON logs with request ids, plus token and cost counters per model route.
    </td>
    <td valign="top">
      <h4>🧪 Offline demo</h4>
      A deterministic fake model and seeded SQLite data. No API key needed to run the whole stack.
    </td>
  </tr>
</table>

## 🚀 Quickstart

You need [uv](https://docs.astral.sh/uv/).
It installs the right Python (3.12) for you.

```bash
git clone https://github.com/Huy-Hieuu/autonomous-merchant-ai.git && cd autonomous-merchant-ai
uv sync
uv run uvicorn --factory autonomous_merchant_ai.api.app:create_app --reload
```

Open http://localhost:8000 for the web chat, or http://localhost:8000/docs for the API.
This runs the offline demo: the fake model only echoes your message, but the API, agent, memory and data all run for real.

**Connect a real model** to get answers like the one above:

```bash
# OpenAI
export OPENAI_API_KEY=sk-...
export AMAI_CONFIG=configs/openai.yaml
uv run uvicorn --factory autonomous_merchant_ai.api.app:create_app
```

```bash
# Your own model, for example with Ollama
ollama pull qwen2.5:7b
export LOCAL_MODEL_BASE_URL=http://localhost:11434/v1 LOCAL_MODEL=qwen2.5:7b
export AMAI_CONFIG=configs/self-hosted.yaml
uv run uvicorn --factory autonomous_merchant_ai.api.app:create_app --port 8080
```

Prefer Docker? `docker compose up --build` starts the offline demo.
vLLM, the hybrid setup and the bundled Ollama container are covered in [docs/configuration.md](docs/configuration.md).

## 🔍 How it works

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

One turn, step by step:

```mermaid
sequenceDiagram
    autonumber
    participant U as Merchant
    participant A as Agent loop
    participant R as Router model (optional)
    participant M as Main model
    participant T as Tools + data
    U->>A: "How were sales last week?"
    A->>R: Which tools fit this question?
    R-->>A: sales_summary, top_products
    loop while the model asks for tools (step limit applies)
        A->>M: history + allowed tools
        M-->>A: tool calls
        A->>T: run each call (arguments validated)
        T-->>A: results or errors the model can fix
    end
    M-->>A: final answer
    A-->>U: answer, streamed as it is written
```

The agent only sees normalized types (`Message`, `ToolCall`, `ChatResponse`, ...).
Vendor wire formats stay inside each provider package, so adding a vendor never touches the agent.
The reasoning behind this split is in [ADR 001](docs/adr/001-model-provider-layer.md).

## 📚 Documentation

| Guide | What is inside |
| --- | --- |
| [Configuration](docs/configuration.md) | The YAML format, ready-made configs, self-hosted models, Docker. |
| [HTTP API](docs/api.md) | Endpoints, streaming events, conversation ids, request tracing. |
| [Extending](docs/extending.md) | Add a tool, a model provider, a model capability or your own database. Project layout. |
| [Design decisions](docs/adr/README.md) | Architecture decision records. |

## 🗺️ Roadmap

What works today, and what is still open:

- [x] Agent loop with tools, streaming and per-conversation memory
- [x] OpenAI, OpenAI-compatible and fake providers, chosen per route in config
- [x] Optional router model that narrows the tool set
- [x] Token and cost counters per model route
- [x] Offline demo with seeded SQLite data and Docker setup
- [ ] Use the vision and embeddings capabilities in the agent (the provider interfaces exist, no tool uses them yet)
- [ ] Persistent conversation memory (today it lives in process memory)
- [ ] Speech-to-text, text-to-speech and image generation capabilities
- [ ] Repository adapters for real shop platforms and databases beyond SQLite

## 🤝 Contributing

Contributions are welcome.
Keep changes small, focused and tested.

```bash
uv sync
uv run ruff format . && uv run ruff check .
uv run mypy
uv run pytest
```

Tests use the fake provider and a mocked HTTP transport, so they never call a paid API.
See [CONTRIBUTING.md](CONTRIBUTING.md) for the guidelines.

## 📄 License

[MIT](LICENSE)
