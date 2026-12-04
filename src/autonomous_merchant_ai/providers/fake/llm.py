import json
from collections import deque
from collections.abc import AsyncIterator, Sequence
from typing import Any

from autonomous_merchant_ai.providers.capabilities import LLM
from autonomous_merchant_ai.providers.types import (
    ChatResponse,
    FinishReason,
    Message,
    Role,
    StreamEnd,
    StreamEvent,
    TextDelta,
    ToolCall,
    ToolSpec,
    Usage,
)


def text_reply(text: str) -> ChatResponse:
    """A scripted assistant answer."""
    return ChatResponse(
        message=Message.assistant(text), usage=Usage(input_tokens=10, output_tokens=5)
    )


def tool_call_reply(name: str, call_id: str = "call_1", **arguments: Any) -> ChatResponse:
    """A scripted assistant turn that calls one tool."""
    call = ToolCall(id=call_id, name=name, arguments=json.dumps(arguments))
    return ChatResponse(
        message=Message.assistant(tool_calls=[call]),
        finish_reason=FinishReason.TOOL_CALLS,
        usage=Usage(input_tokens=10, output_tokens=5),
    )


class FakeLLM(LLM):
    """Deterministic LLM: plays back a shared script, then echoes the last user message.

    Every request is recorded in `requests` so tests can assert what the agent sent.
    """

    def __init__(
        self,
        model: str,
        script: deque[ChatResponse],
        requests: list[tuple[list[Message], list[ToolSpec]]],
    ) -> None:
        self.model = model
        self._script = script
        self._requests = requests

    async def stream(
        self, messages: Sequence[Message], tools: Sequence[ToolSpec] = ()
    ) -> AsyncIterator[StreamEvent]:
        self._requests.append((list(messages), list(tools)))
        response = self._script.popleft() if self._script else self._echo(messages)
        response = response.model_copy(update={"model": self.model})
        for word in response.message.text.split(" "):
            if word:
                yield TextDelta(text=word + " ")
        yield StreamEnd(response=response)

    @staticmethod
    def _echo(messages: Sequence[Message]) -> ChatResponse:
        last_user = next((m.text for m in reversed(messages) if m.role is Role.USER), "")
        return text_reply(f"(fake model) You said: {last_user}")
