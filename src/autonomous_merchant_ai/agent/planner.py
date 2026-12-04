"""Optional cheap pre-step: a small model picks which tools the main model sees.

Fewer tools per request means fewer tokens and fewer wrong calls as the tool set grows.
Enabled when the `llm.router` route is configured.
"""

import logging

from autonomous_merchant_ai.agent.prompts import tool_router_prompt
from autonomous_merchant_ai.providers.capabilities import LLM
from autonomous_merchant_ai.providers.types import Message
from autonomous_merchant_ai.tools.registry import ToolRegistry

logger = logging.getLogger(__name__)


class ToolPlanner:
    def __init__(self, llm: LLM, tools: ToolRegistry) -> None:
        self._llm = llm
        self._tools = tools

    async def select_tools(self, user_message: str) -> set[str] | None:
        """Tool names to offer, an empty set for none, or None to offer all (unclear answer)."""
        response = await self._llm.complete(
            [Message.system(tool_router_prompt(self._tools.catalog())), Message.user(user_message)]
        )
        answer = response.message.text.strip().lower()
        if answer.strip(" .\"'") == "none":
            return set()
        picked = {name.strip(" .\"'`") for name in answer.split(",")} & set(self._tools.names)
        logger.info("tools selected", extra={"tools": sorted(picked), "raw": answer[:200]})
        return picked or None
