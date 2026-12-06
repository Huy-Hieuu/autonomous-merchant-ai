"""The agent loop: ask the model, run the tools it calls, repeat until it answers."""

import logging
from collections.abc import AsyncIterator

from autonomous_merchant_ai.agent.events import (
    AgentEvent,
    DoneEvent,
    TextDeltaEvent,
    ToolCallEvent,
    ToolResultEvent,
    ToolsSelectedEvent,
)
from autonomous_merchant_ai.agent.planner import ToolPlanner
from autonomous_merchant_ai.agent.prompts import system_prompt
from autonomous_merchant_ai.config.settings import Settings
from autonomous_merchant_ai.memory.store import ConversationStore
from autonomous_merchant_ai.providers.capabilities import LLM
from autonomous_merchant_ai.providers.errors import ProviderError
from autonomous_merchant_ai.providers.types import ChatResponse, Message, StreamEnd, Usage
from autonomous_merchant_ai.tools.base import ToolContext
from autonomous_merchant_ai.tools.registry import ToolRegistry

logger = logging.getLogger(__name__)

STEP_LIMIT_REPLY = "I stopped because this needed too many steps. Please narrow the request."
EMPTY_REPLY = "The model returned an empty answer. Please try again or rephrase."


class Agent:
    def __init__(
        self,
        *,
        llm: LLM,
        tools: ToolRegistry,
        memory: ConversationStore,
        tool_context: ToolContext,
        settings: Settings,
        planner: ToolPlanner | None = None,
    ) -> None:
        self._llm = llm
        self._tools = tools
        self._memory = memory
        self._ctx = tool_context
        self._settings = settings
        self._planner = planner

    async def run(self, conversation_id: str, user_text: str) -> AsyncIterator[AgentEvent]:
        """Handle one user turn. On `ProviderError` it propagates and nothing is saved."""
        history = await self._memory.load(conversation_id)
        turn = [Message.user(user_text)]
        tool_names = await self._planner.select_tools(user_text) if self._planner else None
        specs = self._tools.specs(tool_names)
        if self._planner:
            yield ToolsSelectedEvent(tools=[spec.name for spec in specs])
        prompt = system_prompt(
            self._settings.merchant.name,
            self._settings.merchant.currency,
            self._ctx.now().date(),
        )
        usage = Usage()
        steps = 0
        while True:
            if steps == self._settings.agent.max_steps:
                turn.append(Message.assistant(STEP_LIMIT_REPLY))
                yield TextDeltaEvent(text=STEP_LIMIT_REPLY)
                break
            steps += 1
            response: ChatResponse | None = None
            async for event in self._llm.stream([Message.system(prompt), *history, *turn], specs):
                if isinstance(event, StreamEnd):
                    response = event.response
                else:
                    yield TextDeltaEvent(text=event.text)
            if response is None:
                raise ProviderError("model stream ended without a final response")
            usage += response.usage
            message = response.message
            if not message.tool_calls and not message.text.strip():
                # Small self-hosted models sometimes stop with nothing; say so instead of "".
                logger.warning(
                    "empty model answer", extra={"finish_reason": response.finish_reason}
                )
                message = Message.assistant(EMPTY_REPLY)
                yield TextDeltaEvent(text=EMPTY_REPLY)
            turn.append(message)
            if not message.tool_calls:
                break
            for call in message.tool_calls:
                yield ToolCallEvent(
                    id=call.id, name=call.name, arguments=call.arguments, step=steps
                )
                result = await self._tools.execute(call, self._ctx)
                yield ToolResultEvent(
                    id=call.id, name=call.name, content=result.content, is_error=result.is_error
                )
                turn.append(Message.tool(call.id, result.content))
        await self._memory.append(conversation_id, turn)
        logger.info("turn done", extra={"conversation_id": conversation_id, "steps": steps})
        yield DoneEvent(conversation_id=conversation_id, steps=steps, usage=usage)
