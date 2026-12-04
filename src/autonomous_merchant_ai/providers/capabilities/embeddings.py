from abc import ABC, abstractmethod
from collections.abc import Sequence

from autonomous_merchant_ai.providers.types import EmbeddingResult


class EmbeddingModel(ABC):
    """Text in, one vector per input out."""

    model: str

    @abstractmethod
    async def embed(self, texts: Sequence[str]) -> EmbeddingResult: ...
