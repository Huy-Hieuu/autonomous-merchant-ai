"""What the agent reports while it works. The API streams these as server-sent events."""

from typing import Literal

from pydantic import BaseModel

from autonomous_merchant_ai.providers.types import Usage


class ToolsSelectedEvent(BaseModel):
    """The router model narrowed the tool set for this turn. Only sent when a router is on."""

    type: Literal["tools_selected"] = "tools_selected"
    tools: list[str]


class TextDeltaEvent(BaseModel):
    type: Literal["text_delta"] = "text_delta"
    text: str


class ToolCallEvent(BaseModel):
    type: Literal["tool_call"] = "tool_call"
    id: str
    name: str
    arguments: str
    step: int  # which model step asked for it, starting at 1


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


AgentEvent = (
    ToolsSelectedEvent | TextDeltaEvent | ToolCallEvent | ToolResultEvent | DoneEvent | ErrorEvent
)
