from pydantic import BaseModel, Field

from autonomous_merchant_ai.data.entities import OrderStatus
from autonomous_merchant_ai.tools.base import Tool, ToolContext, money


class FindOrdersParams(BaseModel):
    order_id: str | None = Field(default=None, description="Exact order id, e.g. O0042.")
    customer_id: str | None = Field(default=None, description="Only orders of this customer.")
    status: OrderStatus | None = None
    limit: int = Field(default=10, ge=1, le=50)


class FindOrdersTool(Tool[FindOrdersParams]):
    name = "find_orders"
    description = (
        "Look up orders, newest first. Filter by order id, customer id and/or status. "
        "Returns items, total and status for each order."
    )
    params_model = FindOrdersParams

    async def run(self, params: FindOrdersParams, ctx: ToolContext) -> object:
        orders = await ctx.repo.find_orders(**params.model_dump())
        return [
            {
                "order_id": o.id,
                "customer_id": o.customer_id,
                "status": o.status.value,
                "created_at": o.created_at.isoformat(timespec="minutes"),
                "total": money(o.total_cents),
                "items": [f"{i.quantity} x {i.product_name}" for i in o.items],
            }
            for o in orders
        ]
