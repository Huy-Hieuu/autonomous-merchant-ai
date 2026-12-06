# Extending

Each extension point is small on purpose: one file or one package, plus one registry line.

## Add a tool

Create one file in `tools/` with a pydantic params model and a `Tool` subclass, then add it to `default_registry()`.
The params model is both the JSON Schema the model sees and the validation of the arguments it sends.
Invalid arguments and `ToolInputError`s go back to the model as error results, so it can correct itself.

## Add a model provider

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

## Add a model capability

Speech-to-text, text-to-speech and image generation are planned extension points.
To add one: a `Capability` member in `providers/types.py`, an interface in `providers/capabilities/`, a default method on `ModelProvider` that raises, a metering wrapper and accessor in the hub, and implementations in the providers that support it.
The agent does not change.

## Use your own database

Implement the `MerchantRepository` protocol in `data/repository.py` (for example on Postgres or your shop platform's API) and build it in `api/app.py`.
Tools only depend on the protocol.

## Project layout

```text
src/autonomous_merchant_ai/
  api/            FastAPI app factory, routes, request schemas, request-id middleware
    static/       the web console: index.html, css/, js/ (one module per view), fonts/
  agent/          the agent loop, the optional tool planner, all prompts, streamed event types
  tools/          one file per tool, plus base class and registry
  providers/
    types.py      normalized messages, content parts (text, image), tool calls, usage
    base.py       ModelProvider: one vendor or endpoint, declares its capabilities
    capabilities/ one interface per capability: llm.py, vision.py, embeddings.py
    openai/       OpenAI provider: one file per capability, plus wire-format mapping
    openai_compatible/  self-hosted servers that speak the OpenAI API
    demo/         rule-based offline provider for the keyless demo, it really calls the tools
    fake/         scripted offline provider for tests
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
