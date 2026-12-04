import json
from typing import Any

from autonomous_merchant_ai.data.sqlite import SQLiteRepository
from autonomous_merchant_ai.providers.types import ToolCall
from autonomous_merchant_ai.tools.base import ToolContext
from autonomous_merchant_ai.tools.registry import ToolResult, default_registry


async def call(ctx: ToolContext, name: str, **arguments: Any) -> ToolResult:
    tool_call = ToolCall(id="c1", name=name, arguments=json.dumps(arguments))
    return await default_registry().execute(tool_call, ctx)


def test_every_tool_has_an_object_schema() -> None:
    specs = default_registry().specs()
    assert len({s.name for s in specs}) == len(specs) >= 7
    for spec in specs:
        assert spec.parameters["type"] == "object"
        assert spec.description


def test_specs_can_be_filtered() -> None:
    specs = default_registry().specs({"find_orders", "not_a_tool"})
    assert [s.name for s in specs] == ["find_orders"]


async def test_unknown_tool_is_an_error_result(ctx: ToolContext) -> None:
    result = await call(ctx, "launch_rocket")
    assert result.is_error
    assert "unknown tool" in result.content


async def test_invalid_arguments_are_reported_to_the_model(ctx: ToolContext) -> None:
    result = await call(ctx, "update_product", product_id="P001")
    assert result.is_error
    assert "give a new price, a new stock count, or both" in result.content

    broken = ToolCall(id="c1", name="search_products", arguments="{not json")
    assert (await default_registry().execute(broken, ctx)).is_error


async def test_sales_summary_matches_top_products(ctx: ToolContext) -> None:
    window = {"start_date": "2026-06-01", "end_date": "2026-06-15"}
    summary = json.loads((await call(ctx, "sales_summary", **window)).content)
    top = json.loads((await call(ctx, "top_products", limit=20, **window)).content)

    assert summary["revenue_orders"] > 0
    assert sum(float(p["revenue"]) for p in top) == float(summary["revenue"])


async def test_reversed_date_range_is_an_error(ctx: ToolContext) -> None:
    result = await call(ctx, "sales_summary", start_date="2026-06-10", end_date="2026-06-01")
    assert result.is_error
    assert "end_date" in result.content


async def test_update_product_changes_price_and_stock(ctx: ToolContext) -> None:
    result = await call(ctx, "update_product", product_id="P001", price="19.90", stock=5)
    assert not result.is_error
    product = json.loads(result.content)
    assert (product["price"], product["stock"]) == ("19.90", 5)

    missing = await call(ctx, "update_product", product_id="P999", stock=1)
    assert missing.is_error


async def test_find_orders_by_id(ctx: ToolContext) -> None:
    orders = json.loads((await call(ctx, "find_orders", order_id="O0001")).content)
    assert [o["order_id"] for o in orders] == ["O0001"]
    assert orders[0]["items"]


async def test_draft_message_is_saved_not_sent(ctx: ToolContext, repo: SQLiteRepository) -> None:
    customer = json.loads((await call(ctx, "search_customers", query="Sam")).content)[0]
    result = await call(ctx, "draft_customer_message", customer_id=customer["id"], message="Hi!")
    draft = json.loads(result.content)
    assert draft["sent"] is False
    assert draft["to"] == "Sam Lee"


async def test_search_products_sorted_by_stock(ctx: ToolContext) -> None:
    products = json.loads((await call(ctx, "search_products", sort_by="stock", limit=3)).content)
    stocks = [p["stock"] for p in products]
    assert len(stocks) == 3
    assert stocks == sorted(stocks)
