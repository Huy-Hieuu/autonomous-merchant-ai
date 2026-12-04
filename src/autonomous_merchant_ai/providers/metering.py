"""Wrappers that log every model call and feed the usage tracker.

The hub wraps each capability object once, so providers and the agent stay free of metering code.
"""

import logging
import time
from collections.abc import AsyncIterator, Sequence

from autonomous_merchant_ai.config.settings import Pricing
from autonomous_merchant_ai.observability.usage import UsageTracker
from autonomous_merchant_ai.providers.capabilities import LLM, EmbeddingModel, VisionModel
from autonomous_merchant_ai.providers.types import (
    ChatResponse,
    EmbeddingResult,
    ImagePart,
    Message,
    StreamEnd,
    StreamEvent,
    ToolSpec,
    Usage,
)

logger = logging.getLogger(__name__)


class Meter:
    def __init__(self, route: str, model: str, pricing: Pricing, tracker: UsageTracker) -> None:
        self.route, self.model, self.pricing, self.tracker = route, model, pricing, tracker

    def record(self, usage: Usage, started: float) -> None:
        self.tracker.record(self.route, self.model, usage, self.pricing)
        logger.info(
            "model call",
            extra={
                "route": self.route,
                "model": self.model,
                "input_tokens": usage.input_tokens,
                "output_tokens": usage.output_tokens,
                "latency_ms": round((time.perf_counter() - started) * 1000),
            },
        )


class MeteredLLM(LLM):
    def __init__(self, inner: LLM, meter: Meter) -> None:
        self._inner, self._meter, self.model = inner, meter, inner.model

    async def stream(
        self, messages: Sequence[Message], tools: Sequence[ToolSpec] = ()
    ) -> AsyncIterator[StreamEvent]:
        started = time.perf_counter()
        async for event in self._inner.stream(messages, tools):
            if isinstance(event, StreamEnd):
                self._meter.record(event.response.usage, started)
            yield event


class MeteredVision(VisionModel):
    def __init__(self, inner: VisionModel, meter: Meter) -> None:
        self._inner, self._meter, self.model = inner, meter, inner.model

    async def analyze(self, prompt: str, images: Sequence[ImagePart]) -> ChatResponse:
        started = time.perf_counter()
        response = await self._inner.analyze(prompt, images)
        self._meter.record(response.usage, started)
        return response


class MeteredEmbeddings(EmbeddingModel):
    def __init__(self, inner: EmbeddingModel, meter: Meter) -> None:
        self._inner, self._meter, self.model = inner, meter, inner.model

    async def embed(self, texts: Sequence[str]) -> EmbeddingResult:
        started = time.perf_counter()
        result = await self._inner.embed(texts)
        self._meter.record(result.usage, started)
        return result
