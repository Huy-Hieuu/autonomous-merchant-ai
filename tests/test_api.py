"""End to end: HTTP request -> agent -> fake model -> tool -> SQLite -> HTTP response."""

import json
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from autonomous_merchant_ai.api.app import create_app
from autonomous_merchant_ai.providers.fake.llm import text_reply, tool_call_reply
from autonomous_merchant_ai.providers.fake.provider import FakeProvider
from tests.conftest import fake_settings


@pytest.fixture
def provider() -> FakeProvider:
    return FakeProvider()


@pytest.fixture
def client(provider: FakeProvider) -> Iterator[TestClient]:
    app = create_app(fake_settings(), providers={"fake": provider})
    with TestClient(app) as test_client:
        yield test_client


def test_health_and_request_id(client: TestClient) -> None:
    response = client.get("/healthz", headers={"X-Request-ID": "abc123"})
    assert response.json() == {"status": "ok"}
    assert response.headers["x-request-id"] == "abc123"


def test_chat_runs_tools_and_remembers(client: TestClient, provider: FakeProvider) -> None:
    provider.script.extend(
        [tool_call_reply("find_orders", order_id="O0001"), text_reply("Order O0001 is here.")]
    )
    first = client.post("/v1/chat", json={"message": "Where is order O0001?"})
    assert first.status_code == 200
    body = first.json()
    assert body["reply"] == "Order O0001 is here."
    assert body["steps"] == 2
    [tool_call] = body["tool_calls"]
    assert tool_call["name"] == "find_orders"
    assert json.loads(tool_call["result"])[0]["order_id"] == "O0001"

    second = client.post(
        "/v1/chat", json={"message": "thanks", "conversation_id": body["conversation_id"]}
    )
    assert second.json()["reply"] == "(fake model) You said: thanks"
    messages, _ = provider.requests[-1]
    assert any(m.text == "Where is order O0001?" for m in messages)

    usage = client.get("/v1/usage").json()
    assert usage["llm.default"]["requests"] == 3


def test_chat_stream_emits_sse_events(client: TestClient, provider: FakeProvider) -> None:
    provider.script.extend(
        [tool_call_reply("search_products", query="mug"), text_reply("Found it.")]
    )
    with client.stream("POST", "/v1/chat/stream", json={"message": "mug?"}) as response:
        assert response.headers["content-type"].startswith("text/event-stream")
        lines = [line for line in response.iter_lines() if line.startswith("event: ")]
    events = [line.removeprefix("event: ") for line in lines]
    assert events[0] == "tool_call"
    assert events[1] == "tool_result"
    assert "text_delta" in events
    assert events[-1] == "done"


def test_invalid_request_is_rejected(client: TestClient) -> None:
    assert client.post("/v1/chat", json={"message": ""}).status_code == 422
    bad_id = {"message": "hi", "conversation_id": "../etc"}
    assert client.post("/v1/chat", json=bad_id).status_code == 422


def test_web_ui_is_served(client: TestClient) -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert "<title>" in response.text
