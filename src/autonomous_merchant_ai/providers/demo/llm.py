import asyncio
import json
import re
from collections.abc import AsyncIterator, Sequence
from datetime import UTC, date, datetime

from autonomous_merchant_ai.providers.capabilities import LLM
from autonomous_merchant_ai.providers.demo.rules import (
    Scene,
    Step,
    ToolRun,
    is_follow_up,
    next_step,
    pick_tools,
)
from autonomous_merchant_ai.providers.types import (
    ChatResponse,
    FinishReason,
    Message,
    Role,
    StreamEnd,
    StreamEvent,
    TextDelta,
    ToolCall,
    ToolSpec,
    Usage,
)

_CHARS_PER_TOKEN = 4  # rough, like most tokenizers on English text


class DemoLLM(LLM):
    """Rule-based stand-in for a tool-calling model. Offline, deterministic, no API key.

    `role="router"` answers the tool-picking prompt; the default role runs the turn:
    it calls the tools the rules ask for and writes the answer from their results.
    `word_delay_ms` and `think_ms` pace the stream so a UI can show it arriving.
    """

    def __init__(
        self, model: str, *, role: str = "assistant", word_delay_ms: int = 0, think_ms: int = 0
    ) -> None:
        self.model = model
        self._router = role == "router"
        self._word_delay = word_delay_ms / 1000
        self._think = think_ms / 1000

    async def stream(
        self, messages: Sequence[Message], tools: Sequence[ToolSpec] = ()
    ) -> AsyncIterator[StreamEvent]:
        step = self._route(messages) if self._router else self._plan(messages, tools)
        calls = [
            ToolCall(id=f"call_{n}", name=name, arguments=json.dumps(arguments))
            for n, (name, arguments) in enumerate(step.calls, start=_calls_so_far(messages) + 1)
        ]
        await asyncio.sleep(self._think)
        for chunk in re.findall(r"\S+\s*|\s+", step.text):
            yield TextDelta(text=chunk)
            await asyncio.sleep(self._word_delay)
        message = Message.assistant(step.text, calls)
        yield StreamEnd(
            response=ChatResponse(
                message=message,
                finish_reason=FinishReason.TOOL_CALLS if calls else FinishReason.STOP,
                usage=_estimate_usage(messages, tools, message),
                model=self.model,
            )
        )

    @staticmethod
    def _route(messages: Sequence[Message]) -> Step:
        return Step(pick_tools(_last_user_text(messages)))

    @staticmethod
    def _plan(messages: Sequence[Message], tools: Sequence[ToolSpec]) -> Step:
        turn_start = max(i for i, m in enumerate(messages) if m.role is Role.USER)
        question = messages[turn_start].text
        if is_follow_up(question):
            earlier = [m.text for m in messages[:turn_start] if m.role is Role.USER]
            question = f"{earlier[-1]} {question}" if earlier else question
        step = next_step(question, _tool_runs(messages[turn_start + 1 :]), _scene(messages))
        offered = {tool.name for tool in tools}
        missing = sorted({name for name, _ in step.calls} - offered)
        if missing:
            return Step(f"I would need the {', '.join(missing)} tool for that, but it is not on.")
        return step


def _last_user_text(messages: Sequence[Message]) -> str:
    return next((m.text for m in reversed(messages) if m.role is Role.USER), "")


def _calls_so_far(messages: Sequence[Message]) -> int:
    return sum(len(m.tool_calls) for m in messages)


def _tool_runs(turn: Sequence[Message]) -> list[ToolRun]:
    """Pair each tool call of this turn with its result message."""
    results = {m.tool_call_id: m.text for m in turn if m.role is Role.TOOL}
    runs = []
    for call in (call for m in turn for call in m.tool_calls):
        content = results.get(call.id, "Error: no result")
        try:
            runs.append(ToolRun(call.name, json.loads(call.arguments), json.loads(content)))
        except json.JSONDecodeError:  # tool errors are plain text, not JSON
            runs.append(ToolRun(call.name, {}, content.removeprefix("Error: "), is_error=True))
    return runs


def _scene(messages: Sequence[Message]) -> Scene:
    prompt = next((m.text for m in messages if m.role is Role.SYSTEM), "")
    today = re.search(r"Today is (\d{4}-\d{2}-\d{2})", prompt)
    currency = re.search(r"Amounts are in (\w+)", prompt)
    shop = re.search(r"assistant of (.+?), a small shop", prompt)
    return Scene(
        today=date.fromisoformat(today[1]) if today else datetime.now(UTC).date(),
        currency=currency[1] if currency else "USD",
        shop=shop[1] if shop else "the shop",
    )


def _estimate_usage(
    messages: Sequence[Message], tools: Sequence[ToolSpec], reply: Message
) -> Usage:
    sent = sum(len(m.text) + sum(len(c.arguments) for c in m.tool_calls) for m in messages)
    sent += sum(len(tool.model_dump_json()) for tool in tools)
    written = len(reply.text) + sum(len(c.name) + len(c.arguments) for c in reply.tool_calls)
    return Usage(
        input_tokens=max(1, sent // _CHARS_PER_TOKEN),
        output_tokens=max(1, written // _CHARS_PER_TOKEN),
    )
