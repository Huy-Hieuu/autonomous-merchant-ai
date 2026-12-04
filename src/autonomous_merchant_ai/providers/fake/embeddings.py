import hashlib
from collections.abc import Sequence

from autonomous_merchant_ai.providers.capabilities import EmbeddingModel
from autonomous_merchant_ai.providers.types import EmbeddingResult, Usage


class FakeEmbeddings(EmbeddingModel):
    """Deterministic vectors derived from a hash of the text. Same text, same vector."""

    def __init__(self, model: str, dimensions: int = 8) -> None:
        self.model = model
        self._dimensions = dimensions

    async def embed(self, texts: Sequence[str]) -> EmbeddingResult:
        vectors = [
            [byte / 255 for byte in hashlib.sha256(text.encode()).digest()[: self._dimensions]]
            for text in texts
        ]
        return EmbeddingResult(
            vectors=vectors,
            usage=Usage(input_tokens=sum(len(t.split()) for t in texts)),
            model=self.model,
        )
