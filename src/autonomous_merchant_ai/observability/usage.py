"""Token and cost counters per model route, exposed at `GET /v1/usage`."""

from dataclasses import asdict, dataclass

from autonomous_merchant_ai.config.settings import Pricing
from autonomous_merchant_ai.providers.types import Usage


@dataclass
class RouteUsage:
    model: str
    requests: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float = 0.0


class UsageTracker:
    # ponytail: in-process counters, reset on restart.
    # Export to Prometheus/OpenTelemetry when you run more than one replica.
    def __init__(self) -> None:
        self._routes: dict[str, RouteUsage] = {}

    def record(self, route: str, model: str, usage: Usage, pricing: Pricing) -> None:
        stats = self._routes.setdefault(route, RouteUsage(model=model))
        stats.requests += 1
        stats.input_tokens += usage.input_tokens
        stats.output_tokens += usage.output_tokens
        stats.cost_usd += (
            usage.input_tokens * pricing.input_per_1m + usage.output_tokens * pricing.output_per_1m
        ) / 1_000_000

    def snapshot(self) -> dict[str, dict[str, object]]:
        return {route: asdict(stats) for route, stats in sorted(self._routes.items())}
