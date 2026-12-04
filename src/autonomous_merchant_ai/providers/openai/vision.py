from collections.abc import Sequence

from autonomous_merchant_ai.providers.capabilities import LLM, VisionModel
from autonomous_merchant_ai.providers.types import ChatResponse, ImagePart, Message, TextPart


class OpenAIVision(VisionModel):
    """Vision on the Chat Completions API: a user message with image and text parts."""

    def __init__(self, llm: LLM) -> None:
        self._llm = llm
        self.model = llm.model

    async def analyze(self, prompt: str, images: Sequence[ImagePart]) -> ChatResponse:
        return await self._llm.complete([Message.user([*images, TextPart(text=prompt)])])
