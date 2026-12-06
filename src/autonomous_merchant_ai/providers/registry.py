"""Provider types by name. Adding a provider = one package plus one line here."""

from autonomous_merchant_ai.providers.base import ModelProvider
from autonomous_merchant_ai.providers.demo.provider import DemoProvider
from autonomous_merchant_ai.providers.fake.provider import FakeProvider
from autonomous_merchant_ai.providers.openai.provider import OpenAIProvider
from autonomous_merchant_ai.providers.openai_compatible.provider import OpenAICompatibleProvider

PROVIDER_TYPES: dict[str, type[ModelProvider]] = {
    "demo": DemoProvider,
    "fake": FakeProvider,
    "openai": OpenAIProvider,
    "openai_compatible": OpenAICompatibleProvider,
}


def provider_type(type_name: str) -> type[ModelProvider]:
    try:
        return PROVIDER_TYPES[type_name]
    except KeyError:
        raise ValueError(
            f"unknown provider type '{type_name}' (known: {sorted(PROVIDER_TYPES)})"
        ) from None
