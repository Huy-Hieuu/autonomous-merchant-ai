from collections import Counter
from datetime import date

from pydantic import BaseModel, Field

from autonomous_merchant_ai.data.entities import REVENUE_STATUSES
from autonomous_merchant_ai.tools.base import Tool, ToolContext, day_range, money


class SalesSummaryParams(BaseModel):
    start_date: date = Field(description="First day, inclusive (YYYY-MM-DD).")
    end_date: date = Field(description="Last day, inclusive (YYYY-MM-DD).")


class SalesSummaryTool(Tool[SalesSummaryParams]):
    name = "sales_summary"
    description = (
        "Revenue, number of orders and average order value for a date range. "
        "Only paid and shipped orders count as revenue."
    )
    params_model = SalesSummaryParams

    async def run(self, params: SalesSummaryParams, ctx: ToolContext) -> object:
        orders = await ctx.repo.orders_between(*day_range(params.start_date, params.end_date))
        sold = [o for o in orders if o.status in REVENUE_STATUSES]
        revenue = sum(o.total_cents for o in sold)
        return {
            "start_date": params.start_date.isoformat(),
            "end_date": params.end_date.isoformat(),
            "revenue": money(revenue),
            "revenue_orders": len(sold),
            "average_order_value": money(revenue // len(sold)) if sold else money(0),
            "orders_by_status": dict(Counter(o.status.value for o in orders)),
        }
