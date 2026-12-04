from typing import Any, ClassVar

from autonomous_merchant_ai.config.settings import ProviderConfig
from autonomous_merchant_ai.providers.capabilities import LLM, EmbeddingModel, VisionModel
from autonomous_merchant_ai.providers.errors import UnsupportedCapabilityError
from autonomous_merchant_ai.providers.types import Capability


class ModelProvider:
    """One vendor or endpoint: owns its client, credentials, timeouts and retries.

    A provider declares the capabilities it supports in `capabilities` and
    overrides the matching factory methods. Everything else fails clearly.
    """

    capabilities: ClassVar[frozenset[Capability]] = frozenset()

    def __init__(self, name: str, config: ProviderConfig) -> None:
        self.name = name
        self.config = config

    def llm(self, model: str, params: dict[str, Any]) -> LLM:
        raise self._unsupported(Capability.LLM)

    def vision(self, model: str, params: dict[str, Any]) -> VisionModel:
        raise self._unsupported(Capability.VISION)

    def embeddings(self, model: str, params: dict[str, Any]) -> EmbeddingModel:
        raise self._unsupported(Capability.EMBEDDINGS)

    async def aclose(self) -> None:
        """Release network clients. Called once on app shutdown."""

    def _unsupported(self, capability: Capability) -> UnsupportedCapabilityError:
        return UnsupportedCapabilityError(
            f"provider '{self.name}' ({self.config.type}) does not support '{capability}'"
        )
