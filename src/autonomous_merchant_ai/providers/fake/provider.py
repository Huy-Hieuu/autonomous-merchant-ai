from collections import deque
from collections.abc import Iterable
from typing import Any, ClassVar

from autonomous_merchant_ai.config.settings import ProviderConfig
from autonomous_merchant_ai.providers.base import ModelProvider
from autonomous_merchant_ai.providers.capabilities import LLM, EmbeddingModel
from autonomous_merchant_ai.providers.fake.embeddings import FakeEmbeddings
from autonomous_merchant_ai.providers.fake.llm import FakeLLM
from autonomous_merchant_ai.providers.types import Capability, ChatResponse, Message, ToolSpec


class FakeProvider(ModelProvider):
    """Offline, deterministic provider for tests and keyless demos. No network calls."""

    capabilities: ClassVar[frozenset[Capability]] = frozenset(
        {Capability.LLM, Capability.EMBEDDINGS}
    )

    def __init__(
        self,
        name: str = "fake",
        config: ProviderConfig | None = None,
        script: Iterable[ChatResponse] = (),
    ) -> None:
        super().__init__(name, config or ProviderConfig(type="fake"))
        self.script: deque[ChatResponse] = deque(script)
        self.requests: list[tuple[list[Message], list[ToolSpec]]] = []

    def llm(self, model: str, params: dict[str, Any]) -> LLM:
        return FakeLLM(model, self.script, self.requests)

    def embeddings(self, model: str, params: dict[str, Any]) -> EmbeddingModel:
        return FakeEmbeddings(model, **params)
