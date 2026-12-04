"""Business entities. Money is stored in integer minor units (cents) to avoid float errors."""

from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel


class OrderStatus(StrEnum):
    PENDING = "pending"
    PAID = "paid"
    SHIPPED = "shipped"
    CANCELLED = "cancelled"
    REFUNDED = "refunded"


# Orders that count as revenue in sales analytics.
REVENUE_STATUSES = frozenset({OrderStatus.PAID, OrderStatus.SHIPPED})


class Product(BaseModel):
    id: str
    name: str
    category: str
    price_cents: int
    stock: int


class ProductSort(StrEnum):
    NAME = "name"
    STOCK = "stock"  # lowest first
    PRICE = "price"  # cheapest first


class Customer(BaseModel):
    id: str
    name: str
    email: str
    phone: str


class OrderItem(BaseModel):
    product_id: str
    product_name: str
    quantity: int
    unit_price_cents: int


class Order(BaseModel):
    id: str
    customer_id: str
    status: OrderStatus
    created_at: datetime
    items: list[OrderItem]

    @property
    def total_cents(self) -> int:
        return sum(item.quantity * item.unit_price_cents for item in self.items)


class MessageDraft(BaseModel):
    id: str
    customer_id: str
    text: str
    created_at: datetime
