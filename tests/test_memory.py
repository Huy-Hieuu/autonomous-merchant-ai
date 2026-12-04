from autonomous_merchant_ai.memory.store import InMemoryConversationStore, trim_history
from autonomous_merchant_ai.providers.types import Message, Role, ToolCall


def turn(n: int) -> list[Message]:
    call = ToolCall(id=f"c{n}", name="search_products", arguments="{}")
    return [
        Message.user(f"question {n}"),
        Message.assistant(tool_calls=[call]),
        Message.tool(f"c{n}", "[]"),
        Message.assistant(f"answer {n}"),
    ]


def test_trim_cuts_only_at_user_messages() -> None:
    history = turn(1) + turn(2) + turn(3)
    trimmed = trim_history(history, max_messages=6)
    assert trimmed[0].role is Role.USER
    assert trimmed == turn(3)


def test_trim_keeps_short_history() -> None:
    assert trim_history(turn(1), max_messages=10) == turn(1)


async def test_store_appends_and_trims() -> None:
    store = InMemoryConversationStore(max_messages=4)
    await store.append("c", turn(1))
    await store.append("c", turn(2))
    assert await store.load("c") == turn(2)
    assert await store.load("other") == []
