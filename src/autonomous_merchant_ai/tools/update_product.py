from decimal import Decimal
from typing import Self

from pydantic import BaseModel, Field, model_validator

from autonomous_merchant_ai.tools.base import Tool, ToolContext, ToolInputError, money


class UpdateProductParams(BaseModel):
    product_id: str
    price: Decimal | None = Field(
        default=None, ge=0, decimal_places=2, description="New price, e.g. 12.50."
    )
    stock: int | None = Field(default=None, ge=0, description="New stock count.")

    @model_validator(mode="after")
    def _something_to_change(self) -> Self:
        if self.price is None and self.stock is None:
            raise ValueError("give a new price, a new stock count, or both")
        return self


class UpdateProductTool(Tool[UpdateProductParams]):
    name = "update_product"
    description = (
        "Change a product's price and/or stock. Only call this when the merchant "
        "clearly asked for the change."
    )
    params_model = UpdateProductParams

    async def run(self, params: UpdateProductParams, ctx: ToolContext) -> object:
        product = await ctx.repo.update_product(
            params.product_id,
            price_cents=None if params.price is None else int(params.price * 100),
            stock=params.stock,
        )
        if product is None:
            raise ToolInputError(
                f"no product with id {params.product_id}; find it with search_products"
            )
        return {**product.model_dump(exclude={"price_cents"}), "price": money(product.price_cents)}
