# HTTP API

The server is a FastAPI app.
Interactive OpenAPI docs are served at `/docs`.

| Method | Path | What it does |
| --- | --- | --- |
| `GET` | `/` | The web console: static HTML, CSS and ES modules, no build step. |
| `POST` | `/v1/chat` | Run one agent turn, return the answer and the tool calls made. |
| `POST` | `/v1/chat/stream` | Same, as server-sent events: `tools_selected`, `text_delta`, `tool_call`, `tool_result`, then `done` or `error`. |
| `GET` | `/v1/usage` | Requests, tokens and estimated cost per model route since startup. |
| `GET` | `/v1/meta` | How this server is set up: shop, model routes, providers (never credentials) and tool schemas. |
| `POST` | `/v1/tools/{name}` | Run one tool directly, with the same validation as a call from the model. |
| `GET` | `/v1/drafts` | Customer messages the assistant drafted. None of them has been sent. |
| `GET` | `/healthz` | Liveness check. |
| `GET` | `/docs` | OpenAPI docs. |

## One turn

```bash
curl -s localhost:8000/v1/chat -H 'content-type: application/json' \
  -d '{"message": "Which 3 products have the lowest stock?"}'
```

The response has the `reply`, the `tool_calls` the agent made, the number of `steps` and the token `usage`.
Send the returned `conversation_id` with the next message to continue the conversation.

## Streaming

```bash
curl -sN localhost:8000/v1/chat/stream -H 'content-type: application/json' \
  -d '{"message": "How were sales this week?"}'
```

Each event is a server-sent event whose `data` is JSON with a `type` field.

| Event | When | Fields |
| --- | --- | --- |
| `tools_selected` | Once at the start, only when a router model is configured. | `tools`: the tool names offered to the main model. |
| `text_delta` | As the model writes. | `text` |
| `tool_call` | The model asked for a tool. | `id`, `name`, `arguments` (JSON string), `step` (which model step asked, from 1). |
| `tool_result` | The tool finished. | `id`, `name`, `content`, `is_error` |
| `done` | The turn is complete. | `conversation_id`, `steps`, `usage` |
| `error` | The turn failed, for example the model provider is down. | `message` |

## Running a tool directly

```bash
curl -s localhost:8000/v1/tools/search_products -H 'content-type: application/json' \
  -d '{"arguments": {"sort_by": "stock", "limit": 3}}'
```

The response has the tool `name`, its `content` and `is_error`.
Arguments that fail validation come back as an error result (`is_error: true`), the same text the model would get.
An unknown tool name is a `404`.

## Web console

The console at `/` is built on the endpoints above and nothing else.

| View | What it shows | Reads |
| --- | --- | --- |
| Ask | The conversation, a receipt for every tool call, and a trace of each turn. | `/v1/chat/stream` |
| Shop | Catalog, orders, customers and drafts. | `/v1/tools/{name}`, `/v1/drafts` |
| Models | Routes, providers, and usage per route. | `/v1/meta`, `/v1/usage` |
| Tools | Every tool with a form generated from its JSON Schema. | `/v1/meta`, `/v1/tools/{name}` |

Its look is specified in [DESIGN.md](../DESIGN.md).
Screenshots are in [showcase.md](showcase.md).

## Tracing

Every response carries an `X-Request-ID` header, which also appears in the JSON logs.
