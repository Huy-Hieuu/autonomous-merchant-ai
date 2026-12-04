"""Deterministic demo data: a small shop with products, customers and ~90 days of orders."""

import random
from dataclasses import dataclass
from datetime import datetime, timedelta

from autonomous_merchant_ai.data.entities import Customer, Order, OrderItem, OrderStatus, Product

_PRODUCTS = [
    ("Espresso Beans 1kg", "coffee", 2400),
    ("House Blend 500g", "coffee", 1350),
    ("Cold Brew Bottle", "drinks", 450),
    ("Matcha Latte Mix", "drinks", 1800),
    ("Ceramic Mug", "merch", 1200),
    ("Travel Tumbler", "merch", 2600),
    ("Pour-over Kit", "equipment", 3900),
    ("Paper Filters (100)", "equipment", 600),
    ("Butter Croissant", "bakery", 350),
    ("Banana Bread Slice", "bakery", 400),
]
_CUSTOMERS = [
    "Alex Morgan",
    "Sam Lee",
    "Jordan Kim",
    "Taylor Nguyen",
    "Riley Chen",
    "Casey Patel",
    "Morgan Diaz",
    "Jamie Fox",
]
_STATUS_WEIGHTS = {
    OrderStatus.PAID: 50,
    OrderStatus.SHIPPED: 35,
    OrderStatus.PENDING: 8,
    OrderStatus.CANCELLED: 5,
    OrderStatus.REFUNDED: 2,
}


@dataclass(frozen=True)
class DemoData:
    products: list[Product]
    customers: list[Customer]
    orders: list[Order]


def demo_data(now: datetime, *, days: int = 90, seed: int = 42) -> DemoData:
    rng = random.Random(seed)
    products = [
        Product(
            id=f"P{i:03d}", name=name, category=cat, price_cents=price, stock=rng.randint(0, 80)
        )
        for i, (name, cat, price) in enumerate(_PRODUCTS, start=1)
    ]
    customers = [
        Customer(
            id=f"C{i:03d}",
            name=name,
            email=f"{name.split()[0].lower()}@example.com",
            phone=f"+1-555-01{i:02d}",
        )
        for i, name in enumerate(_CUSTOMERS, start=1)
    ]
    orders = []
    for n in range(1, days * 3 + 1):
        picked = rng.sample(products, rng.randint(1, 3))
        orders.append(
            Order(
                id=f"O{n:04d}",
                customer_id=rng.choice(customers).id,
                status=rng.choices(list(_STATUS_WEIGHTS), weights=list(_STATUS_WEIGHTS.values()))[
                    0
                ],
                created_at=now - timedelta(minutes=rng.randint(0, days * 24 * 60)),
                items=[
                    OrderItem(
                        product_id=p.id,
                        product_name=p.name,
                        quantity=rng.randint(1, 4),
                        unit_price_cents=p.price_cents,
                    )
                    for p in picked
                ],
            )
        )
    return DemoData(products=products, customers=customers, orders=orders)
