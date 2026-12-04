from collections.abc import Sequence
from typing import Any

import openai

from autonomous_merchant_ai.providers.capabilities import EmbeddingModel
from autonomous_merchant_ai.providers.errors import ProviderError
from autonomous_merchant_ai.providers.types import EmbeddingResult, Usage


class OpenAIEmbeddings(EmbeddingModel):
    def __init__(self, client: openai.AsyncOpenAI, model: str, params: dict[str, Any]) -> None:
        self._client = client
        self.model = model
        self._params = params

    async def embed(self, texts: Sequence[str]) -> EmbeddingResult:
        try:
            result = await self._client.embeddings.create(
                model=self.model, input=list(texts), **self._params
            )
        except openai.OpenAIError as exc:
            raise ProviderError(f"{self.model}: {exc}") from exc
        return EmbeddingResult(
            vectors=[item.embedding for item in sorted(result.data, key=lambda d: d.index)],
            usage=Usage(input_tokens=result.usage.prompt_tokens),
            model=result.model,
        )
