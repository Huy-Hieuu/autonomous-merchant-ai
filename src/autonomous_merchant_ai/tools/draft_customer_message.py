from pydantic import BaseModel, Field

from autonomous_merchant_ai.tools.base import Tool, ToolContext, ToolInputError


class DraftCustomerMessageParams(BaseModel):
    customer_id: str
    message: str = Field(min_length=1, max_length=2000, description="The full message text.")


class DraftCustomerMessageTool(Tool[DraftCustomerMessageParams]):
    name = "draft_customer_message"
    description = (
        "Save a message to a customer as a draft. Drafts are never sent automatically; "
        "the merchant reviews and sends them."
    )
    params_model = DraftCustomerMessageParams

    async def run(self, params: DraftCustomerMessageParams, ctx: ToolContext) -> object:
        customer = await ctx.repo.get_customer(params.customer_id)
        if customer is None:
            raise ToolInputError(
                f"no customer with id {params.customer_id}; find it with search_customers"
            )
        draft = await ctx.repo.save_message_draft(customer.id, params.message)
        return {"draft_id": draft.id, "to": customer.name, "text": draft.text, "sent": False}
