# Configuration

One YAML file, chosen with `AMAI_CONFIG` (default `configs/demo.yaml`).
Values can reference environment variables as `${NAME}` or `${NAME:-default}`.
Secrets stay in the environment; see [`.env.example`](../.env.example).

## Ready-made configs

| File | What it runs |
| --- | --- |
| [`configs/demo.yaml`](../configs/demo.yaml) | Offline demo: a rule-based model that really calls the tools, no API key. |
| [`configs/fake.yaml`](../configs/fake.yaml) | Echo model for tests and wiring checks. |
| [`configs/openai.yaml`](../configs/openai.yaml) | OpenAI for every route. |
| [`configs/self-hosted.yaml`](../configs/self-hosted.yaml) | Your own OpenAI-compatible server (Ollama, vLLM, LM Studio, TGI, llama.cpp). |
| [`configs/hybrid.yaml`](../configs/hybrid.yaml) | A local model picks tools, OpenAI writes the answers. |

## Shape of a config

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

## Running with your own model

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

## Docker

```bash
docker compose up --build                                   # offline demo
AMAI_CONFIG=configs/openai.yaml OPENAI_API_KEY=sk-... docker compose up --build

# bundled Ollama
AMAI_CONFIG=configs/self-hosted.yaml docker compose --profile self-hosted up --build
docker compose exec ollama ollama pull qwen2.5:7b
```
