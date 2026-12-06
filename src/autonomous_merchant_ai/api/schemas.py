from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from autonomous_merchant_ai.config.settings import MerchantSettings, Pricing
from autonomous_merchant_ai.providers.types import Capability, ToolSpec, Usage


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


class ProviderInfo(BaseModel):
    """One configured provider. Credentials are never included."""

    name: str
    type: str
    base_url: str | None
    capabilities: list[Capability]


class RouteInfo(BaseModel):
    """Which provider and model serve one route, e.g. `llm.router`."""

    capability: Capability
    route: str
    provider: str
    model: str
    params: dict[str, Any]
    pricing: Pricing


class Meta(BaseModel):
    """How this server is set up: shop, model routes and tools."""

    merchant: MerchantSettings
    max_steps: int
    max_messages: int
    demo_data: bool
    providers: list[ProviderInfo]
    routes: list[RouteInfo]
    tools: list[ToolSpec]


class ToolRunRequest(BaseModel):
    arguments: dict[str, Any] = Field(default_factory=dict)


class ToolRunReply(BaseModel):
    name: str
    content: str
    is_error: bool


class DraftInfo(BaseModel):
    """A saved customer message. Drafts are never sent by the assistant."""

    id: str
    customer_id: str
    customer_name: str
    customer_email: str
    text: str
    created_at: datetime
    sent: bool = False
