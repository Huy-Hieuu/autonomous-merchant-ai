from pydantic import BaseModel, Field

from autonomous_merchant_ai.tools.base import Tool, ToolContext


class SearchCustomersParams(BaseModel):
    query: str = Field(description="Part of the customer's name or email, or a customer id.")
    limit: int = Field(default=5, ge=1, le=20)


class SearchCustomersTool(Tool[SearchCustomersParams]):
    name = "search_customers"
    description = "Find customers by name, email or id. Returns id, name, email and phone."
    params_model = SearchCustomersParams

    async def run(self, params: SearchCustomersParams, ctx: ToolContext) -> object:
        customers = await ctx.repo.search_customers(params.query, params.limit)
        return [c.model_dump() for c in customers]
