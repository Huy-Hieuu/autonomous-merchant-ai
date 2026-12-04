"""Provider-neutral types shared by every model capability.

The agent, tools and API only ever see these types. Each provider converts
them to and from its own wire format, so vendor details never leak upward.
"""

from enum import StrEnum
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field


class Capability(StrEnum):
    """What a model can do. Each capability has one small interface in `capabilities/`."""

    LLM = "llm"
    VISION = "vision"
    EMBEDDINGS = "embeddings"


class Role(StrEnum):
    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"
    TOOL = "tool"


class _Frozen(BaseModel):
    model_config = ConfigDict(frozen=True)


class TextPart(_Frozen):
    type: Literal["text"] = "text"
    text: str


class ImagePart(_Frozen):
    """An image given as an http(s) URL or a `data:` URL (base64)."""

    type: Literal["image"] = "image"
    url: str
    detail: Literal["auto", "low", "high"] = "auto"


ContentPart = Annotated[TextPart | ImagePart, Field(discriminator="type")]


class ToolCall(_Frozen):
    """A model's request to call a tool. `arguments` is the raw JSON object text."""

    id: str
    name: str
    arguments: str = "{}"


class ToolSpec(_Frozen):
    """A tool the model may call. `parameters` is a JSON Schema object."""

    name: str
    description: str
    parameters: dict[str, object]


class Message(_Frozen):
    role: Role
    content: list[ContentPart] = Field(default_factory=list)
    tool_calls: list[ToolCall] = Field(default_factory=list)
    tool_call_id: str | None = None

    @property
    def text(self) -> str:
        return "".join(part.text for part in self.content if isinstance(part, TextPart))

    @classmethod
    def system(cls, text: str) -> Self:
        return cls(role=Role.SYSTEM, content=[TextPart(text=text)])

    @classmethod
    def user(cls, content: str | list[ContentPart]) -> Self:
        parts = [TextPart(text=content)] if isinstance(content, str) else content
        return cls(role=Role.USER, content=parts)

    @classmethod
    def assistant(cls, text: str = "", tool_calls: list[ToolCall] | None = None) -> Self:
        parts: list[ContentPart] = [TextPart(text=text)] if text else []
        return cls(role=Role.ASSISTANT, content=parts, tool_calls=tool_calls or [])

    @classmethod
    def tool(cls, tool_call_id: str, text: str) -> Self:
        return cls(role=Role.TOOL, content=[TextPart(text=text)], tool_call_id=tool_call_id)


class Usage(_Frozen):
    input_tokens: int = 0
    output_tokens: int = 0

    def __add__(self, other: "Usage") -> "Usage":
        return Usage(
            input_tokens=self.input_tokens + other.input_tokens,
            output_tokens=self.output_tokens + other.output_tokens,
        )


class FinishReason(StrEnum):
    STOP = "stop"
    TOOL_CALLS = "tool_calls"
    LENGTH = "length"
    OTHER = "other"


class ChatResponse(_Frozen):
    message: Message
    finish_reason: FinishReason = FinishReason.STOP
    usage: Usage = Usage()
    model: str = ""


class TextDelta(_Frozen):
    """A piece of assistant text, emitted while streaming."""

    type: Literal["text_delta"] = "text_delta"
    text: str


class StreamEnd(_Frozen):
    """Always the last stream event: the full assembled response, tool calls included."""

    type: Literal["end"] = "end"
    response: ChatResponse


StreamEvent = TextDelta | StreamEnd


class EmbeddingResult(_Frozen):
    vectors: list[list[float]]
    usage: Usage = Usage()
    model: str = ""
