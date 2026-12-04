"""What the agent reports while it works. The API streams these as server-sent events."""

from typing import Literal

from pydantic import BaseModel

from autonomous_merchant_ai.providers.types import Usage


class TextDeltaEvent(BaseModel):
    type: Literal["text_delta"] = "text_delta"
    text: str


class ToolCallEvent(BaseModel):
    type: Literal["tool_call"] = "tool_call"
    id: str
    name: str
    arguments: str


class ToolResultEvent(BaseModel):
    type: Literal["tool_result"] = "tool_result"
    id: str
    name: str
    content: str
    is_error: bool


class DoneEvent(BaseModel):
    type: Literal["done"] = "done"
    conversation_id: str
    steps: int
    usage: Usage


class ErrorEvent(BaseModel):
    type: Literal["error"] = "error"
    message: str


AgentEvent = TextDeltaEvent | ToolCallEvent | ToolResultEvent | DoneEvent | ErrorEvent
