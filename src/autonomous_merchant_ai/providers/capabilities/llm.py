from abc import ABC, abstractmethod
from collections.abc import AsyncIterator, Sequence

from autonomous_merchant_ai.providers.types import (
    ChatResponse,
    Message,
    StreamEnd,
    StreamEvent,
    ToolSpec,
)


class LLM(ABC):
    """Chat completion with streaming and tool calling."""

    model: str

    @abstractmethod
    def stream(
        self, messages: Sequence[Message], tools: Sequence[ToolSpec] = ()
    ) -> AsyncIterator[StreamEvent]:
        """Yield `TextDelta`s, then exactly one `StreamEnd` with the full response."""

    async def complete(
        self, messages: Sequence[Message], tools: Sequence[ToolSpec] = ()
    ) -> ChatResponse:
        # ponytail: built on stream(); override when a provider has a cheaper non-streaming call.
        async for event in self.stream(messages, tools):
            if isinstance(event, StreamEnd):
                return event.response
        raise RuntimeError(f"{type(self).__name__}.stream() ended without a StreamEnd event")
