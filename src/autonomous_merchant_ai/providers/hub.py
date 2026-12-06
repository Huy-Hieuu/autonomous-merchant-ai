"""The model hub: builds providers from config and serves capability objects by route.

Callers ask for `hub.llm("router")` or `hub.embeddings()` and never see which vendor answers.
"""

from collections.abc import Mapping

from autonomous_merchant_ai.config.settings import ConfigError, ModelRoute, Settings
from autonomous_merchant_ai.observability.usage import UsageTracker
from autonomous_merchant_ai.providers.base import ModelProvider
from autonomous_merchant_ai.providers.capabilities import LLM, EmbeddingModel, VisionModel
from autonomous_merchant_ai.providers.metering import (
    Meter,
    MeteredEmbeddings,
    MeteredLLM,
    MeteredVision,
)
from autonomous_merchant_ai.providers.registry import provider_type
from autonomous_merchant_ai.providers.types import Capability

DEFAULT_ROUTE = "default"


class ModelHub:
    def __init__(
        self,
        providers: Mapping[str, ModelProvider],
        models: Mapping[Capability, Mapping[str, ModelRoute]],
        usage: UsageTracker,
    ) -> None:
        self._providers = dict(providers)
        self._llms: dict[str, LLM] = {}
        self._vision: dict[str, VisionModel] = {}
        self._embeddings: dict[str, EmbeddingModel] = {}
        self._routes: set[tuple[Capability, str]] = set()
        for capability, routes in models.items():
            for name, route in routes.items():
                self._add_route(capability, name, route, usage)

    @classmethod
    def from_settings(
        cls,
        settings: Settings,
        usage: UsageTracker,
        providers: Mapping[str, ModelProvider] | None = None,
    ) -> "ModelHub":
        """Build the configured providers, or use `providers` instead (e.g. a scripted fake)."""
        if providers is not None:
            return cls(providers, settings.models, usage)
        built: dict[str, ModelProvider] = {}
        for name, config in settings.providers.items():
            try:
                built[name] = provider_type(config.type)(name, config)
            except ValueError as exc:
                raise ConfigError(f"providers.{name}: {exc}") from exc
        return cls(built, settings.models, usage)

    def _add_route(
        self, capability: Capability, name: str, route: ModelRoute, usage: UsageTracker
    ) -> None:
        key = f"{capability}.{name}"
        provider = self._providers.get(route.provider)
        if provider is None:
            raise ConfigError(f"models.{key}: unknown provider '{route.provider}'")
        if capability not in provider.capabilities:
            raise ConfigError(
                f"models.{key}: provider '{route.provider}' ({provider.config.type}) "
                f"does not support '{capability}'"
            )
        self._routes.add((capability, name))
        m = Meter(key, route.model, route.pricing, usage)
        match capability:
            case Capability.LLM:
                self._llms[name] = MeteredLLM(provider.llm(route.model, route.params), m)
            case Capability.VISION:
                self._vision[name] = MeteredVision(provider.vision(route.model, route.params), m)
            case Capability.EMBEDDINGS:
                inner = provider.embeddings(route.model, route.params)
                self._embeddings[name] = MeteredEmbeddings(inner, m)

    @property
    def providers(self) -> Mapping[str, ModelProvider]:
        return self._providers

    def has(self, capability: Capability, route: str = DEFAULT_ROUTE) -> bool:
        return (capability, route) in self._routes

    def llm(self, route: str = DEFAULT_ROUTE) -> LLM:
        return _get(self._llms, Capability.LLM, route)

    def vision(self, route: str = DEFAULT_ROUTE) -> VisionModel:
        return _get(self._vision, Capability.VISION, route)

    def embeddings(self, route: str = DEFAULT_ROUTE) -> EmbeddingModel:
        return _get(self._embeddings, Capability.EMBEDDINGS, route)

    async def aclose(self) -> None:
        for provider in self._providers.values():
            await provider.aclose()


def _get[T](routes: Mapping[str, T], capability: Capability, route: str) -> T:
    try:
        return routes[route]
    except KeyError:
        raise ConfigError(f"no model configured for route '{capability}.{route}'") from None
