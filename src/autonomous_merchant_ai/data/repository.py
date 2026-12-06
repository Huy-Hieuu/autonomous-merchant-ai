"""The data access contract. Tools depend on this, never on a concrete database."""

from datetime import datetime
from typing import Protocol

from autonomous_merchant_ai.data.entities import (
    Customer,
    MessageDraft,
    Order,
    OrderStatus,
    Product,
    ProductSort,
)


class MerchantRepository(Protocol):
    async def search_products(
        self, query: str, limit: int, sort_by: ProductSort = ProductSort.NAME
    ) -> list[Product]: ...

    async def update_product(
        self, product_id: str, *, price_cents: int | None, stock: int | None
    ) -> Product | None: ...

    async def find_orders(
        self,
        *,
        order_id: str | None = None,
        customer_id: str | None = None,
        status: OrderStatus | None = None,
        limit: int = 20,
    ) -> list[Order]: ...

    async def orders_between(self, start: datetime, end: datetime) -> list[Order]: ...

    async def search_customers(self, query: str, limit: int) -> list[Customer]: ...

    async def get_customer(self, customer_id: str) -> Customer | None: ...

    async def save_message_draft(self, customer_id: str, text: str) -> MessageDraft: ...

    async def message_drafts(self, limit: int) -> list[MessageDraft]: ...

    async def close(self) -> None: ...
