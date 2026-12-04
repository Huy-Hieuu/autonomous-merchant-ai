from typing import Any, ClassVar

import openai

from autonomous_merchant_ai.config.settings import ProviderConfig
from autonomous_merchant_ai.providers.base import ModelProvider
from autonomous_merchant_ai.providers.capabilities import LLM, EmbeddingModel, VisionModel
from autonomous_merchant_ai.providers.openai.embeddings import OpenAIEmbeddings
from autonomous_merchant_ai.providers.openai.llm import OpenAILLM
from autonomous_merchant_ai.providers.openai.vision import OpenAIVision
from autonomous_merchant_ai.providers.types import Capability


class OpenAIProvider(ModelProvider):
    """The official OpenAI API. Retries with exponential backoff are done by the SDK."""

    capabilities: ClassVar[frozenset[Capability]] = frozenset(Capability)

    def __init__(self, name: str, config: ProviderConfig) -> None:
        super().__init__(name, config)
        self.client = openai.AsyncOpenAI(
            api_key=self._api_key(),
            base_url=config.base_url,
            timeout=config.timeout_s,
            max_retries=config.max_retries,
        )

    def _api_key(self) -> str:
        if self.config.api_key is None:
            raise ValueError(f"provider '{self.name}': api_key is required")
        return self.config.api_key.get_secret_value()

    def llm(self, model: str, params: dict[str, Any]) -> LLM:
        return OpenAILLM(self.client, model, params)

    def vision(self, model: str, params: dict[str, Any]) -> VisionModel:
        return OpenAIVision(self.llm(model, params))

    def embeddings(self, model: str, params: dict[str, Any]) -> EmbeddingModel:
        return OpenAIEmbeddings(self.client, model, params)

    async def aclose(self) -> None:
        await self.client.close()
