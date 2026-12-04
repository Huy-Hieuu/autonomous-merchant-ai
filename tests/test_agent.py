from collections.abc import Sequence

from autonomous_merchant_ai.agent.events import (
    AgentEvent,
    DoneEvent,
    TextDeltaEvent,
    ToolCallEvent,
    ToolResultEvent,
)
from autonomous_merchant_ai.agent.loop import EMPTY_REPLY, STEP_LIMIT_REPLY, Agent
from autonomous_merchant_ai.agent.planner import ToolPlanner
from autonomous_merchant_ai.memory.store import InMemoryConversationStore
from autonomous_merchant_ai.observability.usage import UsageTracker
from autonomous_merchant_ai.providers.fake.llm import text_reply, tool_call_reply
from autonomous_merchant_ai.providers.fake.provider import FakeProvider
from autonomous_merchant_ai.providers.hub import ModelHub
from autonomous_merchant_ai.providers.types import ChatResponse, Role
from autonomous_merchant_ai.tools.base import ToolContext
from autonomous_merchant_ai.tools.registry import default_registry
from tests.conftest import fake_settings


class Harness:
    def __init__(self, ctx: ToolContext, script: Sequence[ChatResponse], *, router: bool = False):
        self.provider = FakeProvider(script=script)
        self.settings = fake_settings(router=router)
        self.usage = UsageTracker()
        hub = ModelHub.from_settings(self.settings, self.usage, {"fake": self.provider})
        tools = default_registry()
        self.memory = InMemoryConversationStore(max_messages=40)
        self.agent = Agent(
            llm=hub.llm(),
            tools=tools,
            memory=self.memory,
            tool_context=ctx,
            settings=self.settings,
            planner=ToolPlanner(hub.llm("router"), tools) if router else None,
        )

    async def run(self, text: str, conversation_id: str = "c1") -> list[AgentEvent]:
        return [event async for event in self.agent.run(conversation_id, text)]


def reply_text(events: list[AgentEvent]) -> str:
    return "".join(e.text for e in events if isinstance(e, TextDeltaEvent)).strip()


async def test_tool_call_then_answer(ctx: ToolContext) -> None:
    h = Harness(
        ctx,
        [
            tool_call_reply("search_products", query="mug"),
            text_reply("The Ceramic Mug costs 12.00."),
        ],
    )
    events = await h.run("How much is the mug?")

    call = next(e for e in events if isinstance(e, ToolCallEvent))
    result = next(e for e in events if isinstance(e, ToolResultEvent))
    assert call.name == result.name == "search_products"
    assert "Ceramic Mug" in result.content and not result.is_error
    assert reply_text(events) == "The Ceramic Mug costs 12.00."
    done = events[-1]
    assert isinstance(done, DoneEvent)
    assert done.steps == 2
    assert done.usage.input_tokens == 20

    # The second model call saw the tool result.
    second_request, tools = h.provider.requests[1]
    assert second_request[-1].role is Role.TOOL
    assert {t.name for t in tools} == set(default_registry().names)
    assert h.usage.snapshot()["llm.default"]["requests"] == 2


async def test_conversation_memory_carries_over(ctx: ToolContext) -> None:
    h = Harness(ctx, [text_reply("Hi Alex."), text_reply("Your name is Alex.")])
    await h.run("I am Alex")
    await h.run("What is my name?")

    second_request, _ = h.provider.requests[1]
    assert [m.text for m in second_request if m.role is Role.USER] == [
        "I am Alex",
        "What is my name?",
    ]
    assert len(await h.memory.load("c1")) == 4


async def test_step_limit_stops_runaway_tool_loops(ctx: ToolContext) -> None:
    max_steps = fake_settings().agent.max_steps
    script = [tool_call_reply("search_products", call_id=f"c{i}", query="x") for i in range(10)]
    h = Harness(ctx, script)
    events = await h.run("loop forever")

    assert reply_text(events) == STEP_LIMIT_REPLY
    assert len(h.provider.requests) == max_steps


async def test_router_limits_tools_offered_to_main_model(ctx: ToolContext) -> None:
    h = Harness(
        ctx,
        [text_reply("sales_summary, top_products"), text_reply("Sales were fine.")],
        router=True,
    )
    await h.run("How were sales last week?")

    router_request, router_tools = h.provider.requests[0]
    assert router_tools == []  # the router answers in text, it calls nothing
    assert "sales_summary" in router_request[0].text
    _, main_tools = h.provider.requests[1]
    assert {t.name for t in main_tools} == {"sales_summary", "top_products"}
    assert set(h.usage.snapshot()) == {"llm.default", "llm.router"}


async def test_router_unclear_answer_offers_all_tools(ctx: ToolContext) -> None:
    h = Harness(ctx, [text_reply("hmm, not sure"), text_reply("ok")], router=True)
    await h.run("hello")
    _, main_tools = h.provider.requests[1]
    assert len(main_tools) == len(default_registry().names)


async def test_empty_model_answer_gets_a_clear_reply(ctx: ToolContext) -> None:
    h = Harness(ctx, [text_reply("")])
    events = await h.run("hi")
    assert reply_text(events) == EMPTY_REPLY
    assert (await h.memory.load("c1"))[-1].text == EMPTY_REPLY
