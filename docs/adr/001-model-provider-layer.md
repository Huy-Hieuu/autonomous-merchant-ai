# 001. Model provider layer split by capability

- Status: Accepted
- Date: 2026-12-04

## Context

The assistant must run on hosted models (OpenAI first) and on self-hosted models (Ollama, vLLM, LM Studio, TGI), and the owner wants to switch or mix them without code changes.
Models also differ in what they can do: chat with tools, vision, embeddings, and later speech or image generation.
One "model driver" class per vendor that does everything would grow a method for every new modality and force every vendor to fake the ones it lacks.
Vendor-specific message formats leaking into the agent would make every new provider an agent change.

## Decision

We split the layer along two axes.

A **`ModelProvider`** is one vendor or endpoint (`providers/base.py`).
It owns the client, credentials, base URL, timeouts and retries, declares the capabilities it supports, and hands out capability objects: `provider.llm(model, params)`, `provider.vision(...)`, `provider.embeddings(...)`.
Unsupported capabilities raise by default.

Each **capability** has one small interface in `providers/capabilities/`:
`LLM` (streaming chat with tool calling, with `complete()` derived from `stream()`), `VisionModel` (images plus prompt in, text out) and `EmbeddingModel` (texts in, vectors out).

All capabilities share **normalized types** in `providers/types.py`: messages with text and image parts, tool specs, tool calls (arguments kept as raw JSON text), usage and finish reasons.
Streaming yields `TextDelta`s and always ends with one `StreamEnd` that carries the fully assembled response, so callers never reassemble vendor-specific tool-call fragments.

Config names **routes** per capability (`llm.default`, `llm.router`, `vision.default`, `embeddings.default`), each pointing to a provider and a model with its own generation `params` and `pricing`.
The `ModelHub` (`providers/hub.py`) builds providers from config, checks at startup that every route's provider supports its capability, wraps each capability object with metering, and serves them by route name.

Concrete providers:

- `openai`: the official API through the official SDK, which already does retries with exponential backoff.
- `openai_compatible`: the same code with a required `base_url` and an optional key; this one provider covers vLLM, Ollama, LM Studio, TGI and llama.cpp.
- `fake`: deterministic and offline, for tests and keyless demos.

Anthropic and other vendors are left as documented extension points to keep the first version small.

## Consequences

- Adding a provider is one package and one registry line; adding a capability is one interface plus implementations, with no agent changes.
- Choosing or mixing models (a cheap router, a strong answer model, a local embedding model) is a config change.
- Misconfiguration fails at startup, not on the first request.
- The agent, tools and API are tested against the fake provider; the OpenAI mapping is tested through the real SDK against a mocked HTTP transport, so no test calls a paid API.
- Generation parameters are passed through per route without normalization; this keeps vendor quirks (for example reasoning models rejecting `temperature`) in config, at the cost of params not being portable between vendors.
- `complete()` is built on streaming; a provider can override it if a non-streaming call is cheaper.
- We do not use an agent framework (such as LangChain); the loop and the provider layer are small enough to own, and owning them keeps the types explicit.

## Related

- `src/autonomous_merchant_ai/providers/`
- `configs/` for route examples
- README, section "Extending"
