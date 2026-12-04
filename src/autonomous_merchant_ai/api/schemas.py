from pydantic import BaseModel, Field

from autonomous_merchant_ai.providers.types import Usage


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=8000)
    conversation_id: str | None = Field(
        default=None,
        max_length=64,
        pattern=r"^[A-Za-z0-9_-]+$",
        description="Continue this conversation. Omit to start a new one.",
    )


class ToolCallSummary(BaseModel):
    name: str
    arguments: str
    result: str
    is_error: bool


class ChatReply(BaseModel):
    conversation_id: str
    reply: str
    tool_calls: list[ToolCallSummary]
    steps: int
    usage: Usage
