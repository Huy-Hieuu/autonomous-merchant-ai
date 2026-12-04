import uuid
from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse

from autonomous_merchant_ai.agent.events import (
    DoneEvent,
    ErrorEvent,
    TextDeltaEvent,
    ToolCallEvent,
    ToolResultEvent,
)
from autonomous_merchant_ai.api.deps import Services, get_services
from autonomous_merchant_ai.api.schemas import ChatReply, ChatRequest, ToolCallSummary
from autonomous_merchant_ai.providers.errors import ProviderError

router = APIRouter(prefix="/v1/chat", tags=["chat"])

ServicesDep = Annotated[Services, Depends(get_services)]


@router.post("")
async def chat(body: ChatRequest, services: ServicesDep) -> ChatReply:
    """Run one agent turn and return the final answer."""
    conversation_id = body.conversation_id or uuid.uuid4().hex
    text: list[str] = []
    arguments: dict[str, str] = {}
    tool_calls: list[ToolCallSummary] = []
    try:
        async for event in services.agent.run(conversation_id, body.message):
            match event:
                case TextDeltaEvent():
                    text.append(event.text)
                case ToolCallEvent():
                    arguments[event.id] = event.arguments
                case ToolResultEvent():
                    tool_calls.append(
                        ToolCallSummary(
                            name=event.name,
                            arguments=arguments[event.id],
                            result=event.content,
                            is_error=event.is_error,
                        )
                    )
                case DoneEvent():
                    return ChatReply(
                        conversation_id=conversation_id,
                        reply="".join(text).strip(),
                        tool_calls=tool_calls,
                        steps=event.steps,
                        usage=event.usage,
                    )
    except ProviderError as exc:
        raise HTTPException(status_code=502, detail=f"model provider error: {exc}") from exc
    raise HTTPException(status_code=500, detail="agent ended without a result")


@router.post("/stream")
async def chat_stream(body: ChatRequest, services: ServicesDep) -> StreamingResponse:
    """Run one agent turn as server-sent events.

    Events: text_delta, tool_call, tool_result, then done (or error).
    """
    conversation_id = body.conversation_id or uuid.uuid4().hex

    async def events() -> AsyncIterator[str]:
        try:
            async for event in services.agent.run(conversation_id, body.message):
                yield _sse(event.type, event.model_dump_json())
        except ProviderError as exc:
            yield _sse(
                "error", ErrorEvent(message=f"model provider error: {exc}").model_dump_json()
            )

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


def _sse(event: str, data: str) -> str:
    return f"event: {event}\ndata: {data}\n\n"
