"""Mapping between normalized types and the OpenAI Chat Completions wire format.

Shared by the `openai` and `openai_compatible` providers (vLLM, Ollama, LM Studio, TGI, ...).
"""

from collections.abc import Sequence
from dataclasses import dataclass, field

from openai.types.chat import (
    ChatCompletionChunk,
    ChatCompletionContentPartParam,
    ChatCompletionMessageParam,
    ChatCompletionToolParam,
)

from autonomous_merchant_ai.providers.types import (
    ChatResponse,
    FinishReason,
    ImagePart,
    Message,
    Role,
    TextPart,
    ToolCall,
    ToolSpec,
    Usage,
)

_FINISH_REASONS = {
    "stop": FinishReason.STOP,
    "tool_calls": FinishReason.TOOL_CALLS,
    "function_call": FinishReason.TOOL_CALLS,
    "length": FinishReason.LENGTH,
}


def to_openai_messages(messages: Sequence[Message]) -> list[ChatCompletionMessageParam]:
    return [_to_openai_message(message) for message in messages]


def _to_openai_message(message: Message) -> ChatCompletionMessageParam:
    match message.role:
        case Role.SYSTEM:
            return {"role": "system", "content": message.text}
        case Role.USER:
            if all(isinstance(part, TextPart) for part in message.content):
                return {"role": "user", "content": message.text}
            return {"role": "user", "content": [_to_openai_part(p) for p in message.content]}
        case Role.ASSISTANT:
            if not message.tool_calls:
                return {"role": "assistant", "content": message.text}
            return {
                "role": "assistant",
                "content": message.text or None,
                "tool_calls": [
                    {
                        "id": call.id,
                        "type": "function",
                        "function": {"name": call.name, "arguments": call.arguments},
                    }
                    for call in message.tool_calls
                ],
            }
        case Role.TOOL:
            return {
                "role": "tool",
                "tool_call_id": message.tool_call_id or "",
                "content": message.text,
            }


def _to_openai_part(part: TextPart | ImagePart) -> ChatCompletionContentPartParam:
    if isinstance(part, TextPart):
        return {"type": "text", "text": part.text}
    return {"type": "image_url", "image_url": {"url": part.url, "detail": part.detail}}


def to_openai_tools(tools: Sequence[ToolSpec]) -> list[ChatCompletionToolParam]:
    return [
        {
            "type": "function",
            "function": {
                "name": tool.name,
                "description": tool.description,
                "parameters": tool.parameters,
            },
        }
        for tool in tools
    ]


@dataclass
class _PartialToolCall:
    id: str = ""
    name: str = ""
    arguments: str = ""


@dataclass
class StreamAccumulator:
    """Assembles streamed chunks (text, tool-call fragments, usage) into one `ChatResponse`."""

    model: str
    text: list[str] = field(default_factory=list)
    tool_calls: dict[int, _PartialToolCall] = field(default_factory=dict)
    finish_reason: FinishReason = FinishReason.STOP
    usage: Usage = field(default_factory=Usage)

    def add(self, chunk: ChatCompletionChunk) -> str:
        """Consume one chunk and return its new assistant text (may be empty)."""
        if chunk.usage is not None:
            self.usage = Usage(
                input_tokens=chunk.usage.prompt_tokens,
                output_tokens=chunk.usage.completion_tokens,
            )
        if chunk.model:
            self.model = chunk.model
        if not chunk.choices:
            return ""
        choice = chunk.choices[0]
        if choice.finish_reason:
            self.finish_reason = _FINISH_REASONS.get(choice.finish_reason, FinishReason.OTHER)
        for fragment in choice.delta.tool_calls or []:
            partial = self.tool_calls.setdefault(fragment.index, _PartialToolCall())
            partial.id = fragment.id or partial.id
            if fragment.function is not None:
                partial.name += fragment.function.name or ""
                partial.arguments += fragment.function.arguments or ""
        text = choice.delta.content or ""
        if text:
            self.text.append(text)
        return text

    def response(self) -> ChatResponse:
        calls = [
            ToolCall(id=p.id or f"call_{i}", name=p.name, arguments=p.arguments or "{}")
            for i, p in sorted(self.tool_calls.items())
        ]
        # Some self-hosted servers report "stop" even when they emitted tool calls.
        finish = FinishReason.TOOL_CALLS if calls else self.finish_reason
        return ChatResponse(
            message=Message.assistant("".join(self.text), calls),
            finish_reason=finish,
            usage=self.usage,
            model=self.model,
        )
