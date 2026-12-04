# HTTP API

The server is a FastAPI app.
Interactive OpenAPI docs are served at `/docs`.

| Method | Path | What it does |
| --- | --- | --- |
| `GET` | `/` | Minimal web chat, a single static page. |
| `POST` | `/v1/chat` | Run one agent turn, return the answer and the tool calls made. |
| `POST` | `/v1/chat/stream` | Same, as server-sent events: `text_delta`, `tool_call`, `tool_result`, then `done` or `error`. |
| `GET` | `/v1/usage` | Requests, tokens and estimated cost per model route since startup. |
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

## Tracing

Every response carries an `X-Request-ID` header, which also appears in the JSON logs.
