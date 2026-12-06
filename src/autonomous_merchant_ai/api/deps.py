from dataclasses import dataclass

from fastapi import Request

from autonomous_merchant_ai.agent.loop import Agent
from autonomous_merchant_ai.config.settings import Settings
from autonomous_merchant_ai.observability.usage import UsageTracker
from autonomous_merchant_ai.providers.hub import ModelHub
from autonomous_merchant_ai.tools.base import ToolContext
from autonomous_merchant_ai.tools.registry import ToolRegistry


@dataclass(frozen=True)
class Services:
    """Long-lived objects built at startup and shared by all requests."""

    agent: Agent
    usage: UsageTracker
    settings: Settings
    hub: ModelHub
    tools: ToolRegistry
    tool_context: ToolContext


def get_services(request: Request) -> Services:
    services: Services = request.app.state.services
    return services
