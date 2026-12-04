from pydantic import BaseModel, Field

from autonomous_merchant_ai.data.entities import ProductSort
from autonomous_merchant_ai.tools.base import Tool, ToolContext, money


class SearchProductsParams(BaseModel):
    query: str = Field(
        default="", description="Words from the name or category, or a product id. Empty = all."
    )
    sort_by: ProductSort = Field(
        default=ProductSort.NAME, description="name, stock (lowest first) or price (lowest first)."
    )
    limit: int = Field(default=10, ge=1, le=50)


class SearchProductsTool(Tool[SearchProductsParams]):
    name = "search_products"
    description = (
        "Search or list the product catalog, e.g. sort by stock to find low-stock items. "
        "Returns id, name, category, price and stock."
    )
    params_model = SearchProductsParams

    async def run(self, params: SearchProductsParams, ctx: ToolContext) -> object:
        products = await ctx.repo.search_products(params.query, params.limit, params.sort_by)
        return [
            {**p.model_dump(exclude={"price_cents"}), "price": money(p.price_cents)}
            for p in products
        ]
