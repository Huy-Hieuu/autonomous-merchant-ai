from collections import defaultdict
from datetime import date

from pydantic import BaseModel, Field

from autonomous_merchant_ai.data.entities import REVENUE_STATUSES
from autonomous_merchant_ai.tools.base import Tool, ToolContext, day_range, money


class TopProductsParams(BaseModel):
    start_date: date = Field(description="First day, inclusive (YYYY-MM-DD).")
    end_date: date = Field(description="Last day, inclusive (YYYY-MM-DD).")
    limit: int = Field(default=5, ge=1, le=20)


class TopProductsTool(Tool[TopProductsParams]):
    name = "top_products"
    description = "Best-selling products by revenue in a date range, with units sold."
    params_model = TopProductsParams

    async def run(self, params: TopProductsParams, ctx: ToolContext) -> object:
        # ponytail: aggregates in Python; move to SQL GROUP BY when order volume makes this slow.
        orders = await ctx.repo.orders_between(*day_range(params.start_date, params.end_date))
        units: dict[str, int] = defaultdict(int)
        revenue: dict[str, int] = defaultdict(int)
        names: dict[str, str] = {}
        for order in orders:
            if order.status not in REVENUE_STATUSES:
                continue
            for item in order.items:
                units[item.product_id] += item.quantity
                revenue[item.product_id] += item.quantity * item.unit_price_cents
                names[item.product_id] = item.product_name
        ranked = sorted(revenue, key=lambda pid: revenue[pid], reverse=True)[: params.limit]
        return [
            {
                "product_id": pid,
                "name": names[pid],
                "units": units[pid],
                "revenue": money(revenue[pid]),
            }
            for pid in ranked
        ]
