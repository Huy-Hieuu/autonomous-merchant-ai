"""The keyless demo end to end: HTTP -> agent -> rule-based demo model -> tools -> SQLite.

Also covers the endpoints the web console reads: /v1/meta, /v1/tools/{name}, /v1/drafts.
"""

import json
import re
from collections.abc import Iterator
from datetime import date
from typing import Any

import pytest
from fastapi.testclient import TestClient

from autonomous_merchant_ai.api.app import create_app
from autonomous_merchant_ai.config.settings import ModelRoute, ProviderConfig, Settings
from autonomous_merchant_ai.providers.types import Capability

SALES = "How were sales in the last 7 days? And my top 3 products?"


def demo_settings() -> Settings:
    return Settings(
        providers={"demo": ProviderConfig(type="demo")},
        models={
            Capability.LLM: {
                "default": ModelRoute(provider="demo", model="demo-analyst"),
                "router": ModelRoute(
                    provider="demo", model="demo-router", params={"role": "router"}
                ),
            }
        },
    )


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(create_app(demo_settings())) as test_client:
        yield test_client


def chat(client: TestClient, message: str, conversation_id: str | None = None) -> dict[str, Any]:
    response = client.post(
        "/v1/chat", json={"message": message, "conversation_id": conversation_id}
    )
    assert response.status_code == 200
    body: dict[str, Any] = response.json()
    return body


def run_tool(client: TestClient, name: str, **arguments: Any) -> dict[str, Any]:
    response = client.post(f"/v1/tools/{name}", json={"arguments": arguments})
    assert response.status_code == 200
    body: dict[str, Any] = response.json()
    return body


def test_sales_answer_quotes_the_numbers_the_tools_returned(client: TestClient) -> None:
    body = chat(client, SALES)
    summary, top = body["tool_calls"]
    assert (summary["name"], top["name"]) == ("sales_summary", "top_products")
    assert json.loads(summary["result"])["revenue"] in body["reply"]
    assert json.loads(top["result"])[0]["name"] in body["reply"]
    assert body["steps"] == 2


def test_follow_up_reuses_the_previous_question(client: TestClient) -> None:
    first = chat(client, "How were sales in the last 7 days?")
    second = chat(client, "And the last 30 days?", first["conversation_id"])
    [call] = second["tool_calls"]
    assert call["name"] == "sales_summary"
    arguments = json.loads(call["arguments"])
    days = date.fromisoformat(arguments["end_date"]) - date.fromisoformat(arguments["start_date"])
    assert days.days == 29


def test_price_update_changes_the_catalog(client: TestClient) -> None:
    body = chat(client, "Set the price of Ceramic Mug to 13.50")
    assert [call["name"] for call in body["tool_calls"]] == ["search_products", "update_product"]
    [mug] = json.loads(run_tool(client, "search_products", query="Ceramic Mug")["content"])
    assert mug["price"] == "13.50"


def test_draft_is_saved_and_not_sent(client: TestClient) -> None:
    assert client.get("/v1/drafts").json() == []
    body = chat(client, "Draft a message to Riley Chen about her latest order")
    assert body["tool_calls"][-1]["name"] == "draft_customer_message"
    [draft] = client.get("/v1/drafts").json()
    assert draft["customer_name"] == "Riley Chen"
    assert draft["sent"] is False
    assert draft["text"] in body["reply"]


def test_stream_reports_the_router_choice_and_step_numbers(client: TestClient) -> None:
    events: list[tuple[str, dict[str, Any]]] = []
    with client.stream("POST", "/v1/chat/stream", json={"message": SALES}) as response:
        kind = ""
        for line in response.iter_lines():
            if line.startswith("event: "):
                kind = line.removeprefix("event: ")
            elif line.startswith("data: "):
                events.append((kind, json.loads(line.removeprefix("data: "))))
    assert events[0] == (
        "tools_selected",
        {"type": "tools_selected", "tools": ["sales_summary", "top_products"]},
    )
    assert [data["step"] for kind, data in events if kind == "tool_call"] == [1, 1]
    assert events[-1][0] == "done"


def test_meta_describes_the_setup_without_credentials(client: TestClient) -> None:
    meta = client.get("/v1/meta").json()
    assert meta["providers"] == [
        {"name": "demo", "type": "demo", "base_url": None, "capabilities": ["llm"]}
    ]
    assert {(r["capability"], r["route"]): r["model"] for r in meta["routes"]} == {
        ("llm", "default"): "demo-analyst",
        ("llm", "router"): "demo-router",
    }
    assert "update_product" in {tool["name"] for tool in meta["tools"]}
    assert meta["demo_data"] is True


def test_tool_endpoint_validates_like_a_model_call(client: TestClient) -> None:
    bad = run_tool(client, "sales_summary", start_date="2026-02-01", end_date="2026-01-01")
    assert bad["is_error"] is True
    assert "end_date must be on or after start_date" in bad["content"]
    assert client.post("/v1/tools/launch_rocket", json={}).status_code == 404


def test_every_asset_the_console_links_is_served(client: TestClient) -> None:
    page = client.get("/").text
    assets = re.findall(r'(?:href|src)="(/[^"]+)"', page)
    assert assets
    for path in assets:
        response = client.get(path)
        assert response.status_code == 200, path
        assert response.headers["cache-control"] == "no-cache", path
