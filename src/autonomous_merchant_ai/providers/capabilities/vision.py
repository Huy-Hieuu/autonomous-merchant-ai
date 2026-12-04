from abc import ABC, abstractmethod
from collections.abc import Sequence

from autonomous_merchant_ai.providers.types import ChatResponse, ImagePart


class VisionModel(ABC):
    """Image(s) plus a text prompt in, text out."""

    model: str

    @abstractmethod
    async def analyze(self, prompt: str, images: Sequence[ImagePart]) -> ChatResponse: ...
