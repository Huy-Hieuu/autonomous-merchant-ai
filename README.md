<p align="center">
  <img src="docs/images/showcase/01-cover.png" alt="Autonomous Merchant AI: ask your shop a question, get an answer with the tool calls that produced it" width="100%">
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
  <a href="#-what-it-does">What it does</a> ·
  <a href="#-quickstart">Quickstart</a> ·
  <a href="#-how-it-works">How it works</a> ·
  <a href="docs/configuration.md">Configuration</a> ·
  <a href="docs/api.md">API</a> ·
  <a href="docs/extending.md">Extending</a> ·
  <a href="docs/adr/README.md">Design decisions</a>
</p>

---

## 📸 What it does

<table>
  <tr>
    <td width="50%" valign="top">
      <a href="docs/images/showcase/02-answers-with-receipts.png"><img src="docs/images/showcase/02-answers-with-receipts.png" alt="A sales question answered with two tool receipts" width="100%"></a>
      <b>Answers with receipts.</b>
      Ask in plain words; every number comes with the tool call that produced it.
    </td>
    <td width="50%" valign="top">
      <a href="docs/images/showcase/03-agent-trace.png"><img src="docs/images/showcase/03-agent-trace.png" alt="The run trace of one turn: router, steps, tools, tokens" width="100%"></a>
      <b>A trace of every turn.</b>
      Which tools the router offered, each step the model took, tokens and request id.
    </td>
  </tr>
  <tr>
    <td valign="top">
      <a href="docs/images/showcase/04-catalog-update.png"><img src="docs/images/showcase/04-catalog-update.png" alt="A price change with the old and the new value" width="100%"></a>
      <b>Change the catalog by asking.</b>
      Updates go through a validated tool, and the receipt shows old and new value.
    </td>
    <td valign="top">
      <a href="docs/images/showcase/05-safe-drafts.png"><img src="docs/images/showcase/05-safe-drafts.png" alt="A customer message saved as a draft and stamped NOT SENT" width="100%"></a>
      <b>It drafts, you send.</b>
      Customer messages are written from the real order, saved as drafts and never sent for you.
    </td>
  </tr>
  <tr>
    <td valign="top">
      <a href="docs/images/showcase/06-model-routing.png"><img src="docs/images/showcase/06-model-routing.png" alt="Model routes with calls, tokens and cost per route" width="100%"></a>
      <b>Swap the model in one YAML file.</b>
      Hosted or self-hosted, one route per job, with calls, tokens and cost per route.
    </td>
    <td valign="top">
      <a href="docs/images/showcase/07-typed-tools.png"><img src="docs/images/showcase/07-typed-tools.png" alt="A tool run by hand, rejected by validation" width="100%"></a>
      <b>Typed tools.</b>
      Arguments are validated before anything runs, and you can run any tool by hand.
    </td>
  </tr>
  <tr>
    <td valign="top">
      <a href="docs/images/showcase/09-dark-mode.png"><img src="docs/images/showcase/09-dark-mode.png" alt="The console in dark mode" width="100%"></a>
      <b>Light and dark.</b>
      Both themes come from the tokens in <a href="DESIGN.md">DESIGN.md</a>.
    </td>
    <td valign="top">
      <a href="docs/images/showcase/10-mobile.png"><img src="docs/images/showcase/10-mobile.png" alt="The console on a phone" width="100%"></a>
      <b>Works on a phone.</b>
      Same app and same code, no separate mobile build.
    </td>
  </tr>
</table>

<sub>
Every screenshot is the real app on the seeded demo shop, with the offline demo model.
The tool calls and the numbers are real; the full set with captions is in <a href="docs/showcase.md">docs/showcase.md</a>.
</sub>

## 🔍 How it works

```mermaid
%%{init: {'theme': 'base', 'themeVariables': {'fontFamily': 'Inter, system-ui, sans-serif', 'primaryColor': '#FFFDF8', 'primaryTextColor': '#1B1813', 'primaryBorderColor': '#1B1813', 'lineColor': '#8A8172', 'secondaryColor': '#F4F0E6', 'tertiaryColor': '#F4F0E6', 'edgeLabelBackground': '#F4F0E6'}}}%%
flowchart LR
    UI["Web console<br/>Ask, Shop, Models, Tools"] -->|"HTTP + SSE"| API["FastAPI<br/>/v1/chat/stream"]
    API --> Agent["Agent loop<br/>plan, call tools, answer"]
    Agent -->|"llm.router: pick tools"| Hub["ModelHub<br/>routes from one YAML file"]
    Agent -->|"llm.default: answer + tool calls"| Hub
    Agent --> Tools["Tool registry<br/>7 typed tools"]
    Agent --> Memory["Conversation memory"]
    Tools --> Repo["MerchantRepository"]
    Repo --> SQLite[("SQLite")]
    Hub --> OpenAI["openai"]
    Hub --> Compat["openai_compatible"]
    Hub --> Offline["demo and fake<br/>offline"]
    Compat --> SelfHosted["Ollama, vLLM,<br/>LM Studio, TGI"]
    classDef core fill:#1B1813,stroke:#1B1813,color:#FFFDF8
    classDef accent fill:#E5532A,stroke:#1B1813,color:#FFFDF8
    class Agent accent
    class Hub,Tools core
```

One turn, step by step:

```mermaid
%%{init: {'theme': 'base', 'themeVariables': {'fontFamily': 'Inter, system-ui, sans-serif', 'primaryColor': '#FFFDF8', 'primaryTextColor': '#1B1813', 'primaryBorderColor': '#1B1813', 'lineColor': '#5C5548', 'actorBkg': '#FFFDF8', 'actorBorder': '#1B1813', 'actorTextColor': '#1B1813', 'actorLineColor': '#8A8172', 'signalColor': '#5C5548', 'signalTextColor': '#1B1813', 'labelBoxBkgColor': '#FFFDF8', 'labelBoxBorderColor': '#8A8172', 'labelTextColor': '#1B1813', 'loopTextColor': '#1B1813', 'sequenceNumberColor': '#FFFDF8'}}}%%
sequenceDiagram
    autonumber
    participant U as Merchant
    participant A as Agent loop
    participant R as Router model (optional)
    participant M as Main model
    participant T as Tools + data
    rect rgb(244, 240, 230)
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
    end
```

The agent only sees normalized types (`Message`, `ToolCall`, `ChatResponse`, ...).
Vendor wire formats stay inside each provider package, so adding a vendor never touches the agent.
The reasoning behind this split is in [ADR 001](docs/adr/001-model-provider-layer.md).

## 🚀 Quickstart

You need [uv](https://docs.astral.sh/uv/).
It installs the right Python (3.12) for you.

```bash
git clone https://github.com/Huy-Hieuu/autonomous-merchant-ai.git && cd autonomous-merchant-ai
uv sync
uv run uvicorn --factory autonomous_merchant_ai.api.app:create_app --reload
```

Open http://localhost:8000 for the web console, or http://localhost:8000/docs for the API.
This runs the offline demo, with no API key.
A small rule-based model stands in for the LLM: it really calls the tools, so the API, agent, memory, data and every number are real.
It only understands a handful of question shapes, the ones the console suggests.

**Connect a real model** for free-form questions:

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
      A rule-based demo model that really calls the tools, and seeded SQLite data. No API key needed to run the whole stack.
    </td>
  </tr>
  <tr>
    <td valign="top">
      <h4>🖥️ Web console</h4>
      Chat with a receipt per tool call, a trace per turn, shop data, model routes and a tool playground. Light and dark, phone to desktop.
    </td>
    <td valign="top">
      <h4>🎨 Written design system</h4>
      <a href="DESIGN.md">DESIGN.md</a> holds the tokens and component rules the console is built from, in a format coding agents can read.
    </td>
  </tr>
</table>

## 📚 Documentation

| Guide | What is inside |
| --- | --- |
| [Configuration](docs/configuration.md) | The YAML format, ready-made configs, self-hosted models, Docker. |
| [HTTP API](docs/api.md) | Endpoints, streaming events, conversation ids, request tracing. |
| [Extending](docs/extending.md) | Add a tool, a model provider, a model capability or your own database. Project layout. |
| [Design decisions](docs/adr/README.md) | Architecture decision records. |
| [DESIGN.md](DESIGN.md) | The design system of the web console: tokens, components, light and dark. |
| [Showcase](docs/showcase.md) | Screenshots of the console with one-line captions. |

## 🗺️ Roadmap

What works today, and what is still open:

- [x] Agent loop with tools, streaming and per-conversation memory
- [x] OpenAI, OpenAI-compatible, demo and fake providers, chosen per route in config
- [x] Optional router model that narrows the tool set
- [x] Token and cost counters per model route
- [x] Offline demo with a rule-based model, seeded SQLite data and Docker setup
- [x] Web console: chat with receipts, run trace, shop data, model routes, tool playground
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
