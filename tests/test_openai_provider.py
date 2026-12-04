"""The OpenAI wire mapping, tested through the real SDK against a mocked HTTP transport."""

import json
from collections.abc import Callable
from typing import Any

import httpx
import openai
import pytest

from autonomous_merchant_ai.providers.errors import ProviderError
from autonomous_merchant_ai.providers.openai.convert import to_openai_messages
from autonomous_merchant_ai.providers.openai.embeddings import OpenAIEmbeddings
from autonomous_merchant_ai.providers.openai.llm import OpenAILLM
from autonomous_merchant_ai.providers.openai.vision import OpenAIVision
from autonomous_merchant_ai.providers.types import (
    FinishReason,
    ImagePart,
    Message,
    StreamEnd,
    TextDelta,
    TextPart,
    ToolCall,
    ToolSpec,
)

Handler = Callable[[httpx.Request], httpx.Response]


def client(handler: Handler) -> openai.AsyncOpenAI:
    return openai.AsyncOpenAI(
        api_key="test",
        base_url="http://model.test/v1",
        max_retries=0,
        http_client=httpx.AsyncClient(transport=httpx.MockTransport(handler)),
    )


def sse(*chunks: dict[str, Any]) -> httpx.Response:
    body = "".join(f"data: {json.dumps(c)}\n\n" for c in chunks) + "data: [DONE]\n\n"
    return httpx.Response(200, text=body, headers={"content-type": "text/event-stream"})


def chunk(delta: dict[str, Any], finish: str | None = None) -> dict[str, Any]:
    return {
        "id": "chatcmpl-1",
        "object": "chat.completion.chunk",
        "created": 1,
        "model": "served-model",
        "choices": [{"index": 0, "delta": delta, "finish_reason": finish}],
    }


USAGE_CHUNK = {
    "id": "chatcmpl-1",
    "object": "chat.completion.chunk",
    "created": 1,
    "model": "served-model",
    "choices": [],
    "usage": {"prompt_tokens": 42, "completion_tokens": 7, "total_tokens": 49},
}


def test_messages_map_to_openai_format() -> None:
    call = ToolCall(id="call_1", name="find_orders", arguments='{"order_id": "O1"}')
    image = ImagePart(url="https://example.com/a.png")
    wire = to_openai_messages(
        [
            Message.system("be brief"),
            Message.user("hi"),
            Message.user([TextPart(text="what is this?"), image]),
            Message.assistant(tool_calls=[call]),
            Message.tool("call_1", "[]"),
            Message.assistant("done"),
        ]
    )
    assert wire == [
        {"role": "system", "content": "be brief"},
        {"role": "user", "content": "hi"},
        {
            "role": "user",
            "content": [
                {"type": "text", "text": "what is this?"},
                {
                    "type": "image_url",
                    "image_url": {"url": "https://example.com/a.png", "detail": "auto"},
                },
            ],
        },
        {
            "role": "assistant",
            "content": None,
            "tool_calls": [
                {
                    "id": "call_1",
                    "type": "function",
                    "function": {"name": "find_orders", "arguments": '{"order_id": "O1"}'},
                }
            ],
        },
        {"role": "tool", "tool_call_id": "call_1", "content": "[]"},
        {"role": "assistant", "content": "done"},
    ]


async def test_stream_text_and_usage() -> None:
    requests: list[dict[str, Any]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(json.loads(request.content))
        return sse(
            chunk({"role": "assistant", "content": "Hel"}),
            chunk({"content": "lo"}),
            chunk({}, finish="stop"),
            USAGE_CHUNK,
        )

    llm = OpenAILLM(client(handler), "my-model", {"temperature": 0.1})
    events = [e async for e in llm.stream([Message.user("hi")])]

    assert [e.text for e in events if isinstance(e, TextDelta)] == ["Hel", "lo"]
    end = events[-1]
    assert isinstance(end, StreamEnd)
    assert end.response.message.text == "Hello"
    assert end.response.finish_reason is FinishReason.STOP
    assert end.response.usage.input_tokens == 42
    assert end.response.usage.output_tokens == 7
    assert end.response.model == "served-model"
    sent = requests[0]
    assert sent["model"] == "my-model"
    assert sent["temperature"] == 0.1
    assert sent["stream"] is True
    assert "tools" not in sent


async def test_stream_assembles_tool_call_fragments() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return sse(
            chunk(
                {
                    "role": "assistant",
                    "tool_calls": [
                        {
                            "index": 0,
                            "id": "call_a",
                            "type": "function",
                            "function": {"name": "find_orders", "arguments": ""},
                        }
                    ],
                }
            ),
            chunk({"tool_calls": [{"index": 0, "function": {"arguments": '{"order_id":'}}]}),
            chunk({"tool_calls": [{"index": 0, "function": {"arguments": ' "O1"}'}}]}),
            chunk({}, finish="tool_calls"),
        )

    tool = ToolSpec(name="find_orders", description="d", parameters={"type": "object"})
    response = await OpenAILLM(client(handler), "m", {}).complete([Message.user("x")], [tool])

    assert response.finish_reason is FinishReason.TOOL_CALLS
    assert response.message.tool_calls == [
        ToolCall(id="call_a", name="find_orders", arguments='{"order_id": "O1"}')
    ]


async def test_api_errors_become_provider_errors() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(401, json={"error": {"message": "bad key"}})

    with pytest.raises(ProviderError, match="bad key"):
        await OpenAILLM(client(handler), "m", {}).complete([Message.user("x")])


async def test_vision_sends_image_parts() -> None:
    requests: list[dict[str, Any]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(json.loads(request.content))
        return sse(chunk({"content": "a mug"}, finish="stop"))

    vision = OpenAIVision(OpenAILLM(client(handler), "vision-model", {}))
    response = await vision.analyze("what is it?", [ImagePart(url="data:image/png;base64,AAAA")])

    assert response.message.text == "a mug"
    content = requests[0]["messages"][0]["content"]
    assert content[0]["type"] == "image_url"
    assert content[1] == {"type": "text", "text": "what is it?"}


async def test_embeddings() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "object": "list",
                "model": "emb",
                "data": [
                    {"object": "embedding", "index": 1, "embedding": [0.0, 1.0]},
                    {"object": "embedding", "index": 0, "embedding": [1.0, 0.0]},
                ],
                "usage": {"prompt_tokens": 4, "total_tokens": 4},
            },
        )

    result = await OpenAIEmbeddings(client(handler), "emb", {}).embed(["a", "b"])
    assert result.vectors == [[1.0, 0.0], [0.0, 1.0]]
    assert result.usage.input_tokens == 4
