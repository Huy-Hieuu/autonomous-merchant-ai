from collections.abc import AsyncIterator, Sequence
from typing import Any

import openai

from autonomous_merchant_ai.providers.capabilities import LLM
from autonomous_merchant_ai.providers.errors import ProviderError
from autonomous_merchant_ai.providers.openai.convert import (
    StreamAccumulator,
    to_openai_messages,
    to_openai_tools,
)
from autonomous_merchant_ai.providers.types import (
    Message,
    StreamEnd,
    StreamEvent,
    TextDelta,
    ToolSpec,
)


class OpenAILLM(LLM):
    def __init__(self, client: openai.AsyncOpenAI, model: str, params: dict[str, Any]) -> None:
        self._client = client
        self.model = model
        self._params = params

    async def stream(
        self, messages: Sequence[Message], tools: Sequence[ToolSpec] = ()
    ) -> AsyncIterator[StreamEvent]:
        extra: dict[str, Any] = {"tools": to_openai_tools(tools)} if tools else {}
        accumulator = StreamAccumulator(model=self.model)
        try:
            chunks = await self._client.chat.completions.create(
                model=self.model,
                messages=to_openai_messages(messages),
                stream=True,
                stream_options={"include_usage": True},
                **extra,
                **self._params,
            )
            async for chunk in chunks:
                if text := accumulator.add(chunk):
                    yield TextDelta(text=text)
        except openai.OpenAIError as exc:
            raise ProviderError(f"{self.model}: {exc}") from exc
        yield StreamEnd(response=accumulator.response())
