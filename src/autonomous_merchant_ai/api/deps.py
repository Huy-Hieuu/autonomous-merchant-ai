from dataclasses import dataclass

from fastapi import Request

from autonomous_merchant_ai.agent.loop import Agent
from autonomous_merchant_ai.observability.usage import UsageTracker


@dataclass(frozen=True)
class Services:
    """Long-lived objects built at startup and shared by all requests."""

    agent: Agent
    usage: UsageTracker


def get_services(request: Request) -> Services:
    services: Services = request.app.state.services
    return services
