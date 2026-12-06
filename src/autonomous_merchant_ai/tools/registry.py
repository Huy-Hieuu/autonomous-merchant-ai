"""The tool registry: specs for the model, validated execution for the agent.

Adding a tool = one file with a `Tool` subclass plus one line in `default_registry()`.
"""

import json
import logging
from collections.abc import Collection, Iterable
from dataclasses import dataclass
from typing import Any

from pydantic import ValidationError

from autonomous_merchant_ai.providers.types import ToolCall, ToolSpec
from autonomous_merchant_ai.tools.base import Tool, ToolContext, ToolInputError
from autonomous_merchant_ai.tools.draft_customer_message import DraftCustomerMessageTool
from autonomous_merchant_ai.tools.find_orders import FindOrdersTool
from autonomous_merchant_ai.tools.sales_summary import SalesSummaryTool
from autonomous_merchant_ai.tools.search_customers import SearchCustomersTool
from autonomous_merchant_ai.tools.search_products import SearchProductsTool
from autonomous_merchant_ai.tools.top_products import TopProductsTool
from autonomous_merchant_ai.tools.update_product import UpdateProductTool

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ToolResult:
    content: str
    is_error: bool = False


class ToolRegistry:
    def __init__(self, tools: Iterable[Tool[Any]]) -> None:
        self._tools: dict[str, Tool[Any]] = {}
        for tool in tools:
            if tool.name in self._tools:
                raise ValueError(f"duplicate tool name '{tool.name}'")
            self._tools[tool.name] = tool

    @property
    def names(self) -> list[str]:
        return list(self._tools)

    def __contains__(self, name: str) -> bool:
        return name in self._tools

    def catalog(self) -> str:
        """One line per tool, for prompts that choose between tools."""
        return "\n".join(f"- {t.name}: {t.description}" for t in self._tools.values())

    def specs(self, names: Collection[str] | None = None) -> list[ToolSpec]:
        return [t.spec() for t in self._tools.values() if names is None or t.name in names]

    async def execute(self, call: ToolCall, ctx: ToolContext) -> ToolResult:
        """Run a tool call. Never raises: errors become results the model can react to."""
        tool = self._tools.get(call.name)
        if tool is None:
            return ToolResult(f"Error: unknown tool '{call.name}'", is_error=True)
        try:
            params = tool.params_model.model_validate_json(call.arguments)
            output = await tool.run(params, ctx)
        except ValidationError as exc:
            errors = exc.errors(include_url=False, include_context=False, include_input=False)
            return ToolResult(f"Error: invalid arguments: {json.dumps(errors)}", is_error=True)
        except ToolInputError as exc:
            return ToolResult(f"Error: {exc}", is_error=True)
        except Exception:
            logger.exception("tool failed", extra={"tool": call.name})
            return ToolResult(f"Error: tool '{call.name}' failed unexpectedly", is_error=True)
        return ToolResult(json.dumps(output, default=str))


def default_registry() -> ToolRegistry:
    return ToolRegistry(
        [
            SalesSummaryTool(),
            TopProductsTool(),
            FindOrdersTool(),
            SearchProductsTool(),
            UpdateProductTool(),
            SearchCustomersTool(),
            DraftCustomerMessageTool(),
        ]
    )
