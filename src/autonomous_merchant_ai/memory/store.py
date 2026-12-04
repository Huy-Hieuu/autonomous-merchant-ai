"""Conversation memory: the message history of each conversation."""

from collections.abc import Sequence
from typing import Protocol

from autonomous_merchant_ai.providers.types import Message, Role


class ConversationStore(Protocol):
    async def load(self, conversation_id: str) -> list[Message]: ...

    async def append(self, conversation_id: str, messages: Sequence[Message]) -> None: ...


class InMemoryConversationStore:
    """Keeps the last `max_messages` of each conversation in process memory."""

    # ponytail: process-local and unbounded in conversation count; add a Redis/SQL store
    # behind the same Protocol when you run more than one replica.
    def __init__(self, max_messages: int) -> None:
        self._max_messages = max_messages
        self._conversations: dict[str, list[Message]] = {}

    async def load(self, conversation_id: str) -> list[Message]:
        return list(self._conversations.get(conversation_id, []))

    async def append(self, conversation_id: str, messages: Sequence[Message]) -> None:
        history = self._conversations.setdefault(conversation_id, [])
        history.extend(messages)
        self._conversations[conversation_id] = trim_history(history, self._max_messages)


def trim_history(messages: list[Message], max_messages: int) -> list[Message]:
    """Keep at most `max_messages`, cutting only at a user message.

    Cutting anywhere else could orphan tool results from the tool calls that
    produced them, which providers reject.
    """
    if len(messages) <= max_messages:
        return messages
    for start in range(len(messages) - max_messages, len(messages)):
        if messages[start].role is Role.USER:
            return messages[start:]
    return []
