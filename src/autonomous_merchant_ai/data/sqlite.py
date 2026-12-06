"""SQLite adapter for `MerchantRepository`.

Use `:memory:` for demos and tests, a file path to keep data across restarts.
"""

import uuid
from datetime import UTC, datetime
from typing import Any

import aiosqlite

from autonomous_merchant_ai.data.entities import (
    Customer,
    MessageDraft,
    Order,
    OrderItem,
    OrderStatus,
    Product,
    ProductSort,
)
from autonomous_merchant_ai.data.seed import DemoData

# Fixed SQL per sort option: never interpolate user input into ORDER BY.
_PRODUCT_ORDER = {
    ProductSort.NAME: "name",
    ProductSort.STOCK: "stock, name",
    ProductSort.PRICE: "price_cents, name",
}

_SCHEMA = """
CREATE TABLE IF NOT EXISTS products (
    id TEXT PRIMARY KEY, name TEXT NOT NULL, category TEXT NOT NULL,
    price_cents INTEGER NOT NULL CHECK (price_cents >= 0),
    stock INTEGER NOT NULL CHECK (stock >= 0)
);
CREATE TABLE IF NOT EXISTS customers (
    id TEXT PRIMARY KEY, name TEXT NOT NULL, email TEXT NOT NULL, phone TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS orders (
    id TEXT PRIMARY KEY, customer_id TEXT NOT NULL REFERENCES customers(id),
    status TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS orders_created_at ON orders(created_at);
CREATE TABLE IF NOT EXISTS order_items (
    order_id TEXT NOT NULL REFERENCES orders(id), product_id TEXT NOT NULL REFERENCES products(id),
    product_name TEXT NOT NULL, quantity INTEGER NOT NULL, unit_price_cents INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS message_drafts (
    id TEXT PRIMARY KEY, customer_id TEXT NOT NULL REFERENCES customers(id),
    text TEXT NOT NULL, created_at TEXT NOT NULL
);
"""


class SQLiteRepository:
    def __init__(self, db: aiosqlite.Connection) -> None:
        self._db = db

    @classmethod
    async def connect(cls, path: str) -> "SQLiteRepository":
        db = await aiosqlite.connect(path)
        db.row_factory = aiosqlite.Row
        await db.execute("PRAGMA foreign_keys = ON")
        await db.executescript(_SCHEMA)
        return cls(db)

    async def close(self) -> None:
        await self._db.close()

    async def is_empty(self) -> bool:
        async with self._db.execute("SELECT 1 FROM products LIMIT 1") as cursor:
            return await cursor.fetchone() is None

    async def insert(self, data: DemoData) -> None:
        await self._db.executemany(
            "INSERT INTO products VALUES (:id, :name, :category, :price_cents, :stock)",
            [p.model_dump() for p in data.products],
        )
        await self._db.executemany(
            "INSERT INTO customers VALUES (:id, :name, :email, :phone)",
            [c.model_dump() for c in data.customers],
        )
        await self._db.executemany(
            "INSERT INTO orders VALUES (?, ?, ?, ?)",
            [(o.id, o.customer_id, o.status, o.created_at.isoformat()) for o in data.orders],
        )
        await self._db.executemany(
            "INSERT INTO order_items VALUES (?, ?, ?, ?, ?)",
            [
                (o.id, i.product_id, i.product_name, i.quantity, i.unit_price_cents)
                for o in data.orders
                for i in o.items
            ],
        )
        await self._db.commit()

    async def search_products(
        self, query: str, limit: int, sort_by: ProductSort = ProductSort.NAME
    ) -> list[Product]:
        order = _PRODUCT_ORDER[sort_by]
        rows = await self._fetch(
            "SELECT * FROM products WHERE name LIKE :q OR category LIKE :q OR id = :id "
            f"ORDER BY {order} LIMIT :limit",
            {"q": f"%{query}%", "id": query, "limit": limit},
        )
        return [Product(**row) for row in rows]

    async def update_product(
        self, product_id: str, *, price_cents: int | None, stock: int | None
    ) -> Product | None:
        await self._db.execute(
            "UPDATE products SET price_cents = COALESCE(?, price_cents), "
            "stock = COALESCE(?, stock) WHERE id = ?",
            (price_cents, stock, product_id),
        )
        await self._db.commit()
        rows = await self._fetch("SELECT * FROM products WHERE id = ?", (product_id,))
        return Product(**rows[0]) if rows else None

    async def find_orders(
        self,
        *,
        order_id: str | None = None,
        customer_id: str | None = None,
        status: OrderStatus | None = None,
        limit: int = 20,
    ) -> list[Order]:
        rows = await self._fetch(
            "SELECT * FROM orders WHERE (:id IS NULL OR id = :id) "
            "AND (:customer IS NULL OR customer_id = :customer) "
            "AND (:status IS NULL OR status = :status) "
            "ORDER BY created_at DESC LIMIT :limit",
            {"id": order_id, "customer": customer_id, "status": status, "limit": limit},
        )
        return await self._with_items(rows)

    async def orders_between(self, start: datetime, end: datetime) -> list[Order]:
        rows = await self._fetch(
            "SELECT * FROM orders WHERE created_at >= ? AND created_at < ? ORDER BY created_at",
            (start.isoformat(), end.isoformat()),
        )
        return await self._with_items(rows)

    async def search_customers(self, query: str, limit: int) -> list[Customer]:
        rows = await self._fetch(
            "SELECT * FROM customers WHERE name LIKE :q OR email LIKE :q OR id = :id "
            "ORDER BY name LIMIT :limit",
            {"q": f"%{query}%", "id": query, "limit": limit},
        )
        return [Customer(**row) for row in rows]

    async def get_customer(self, customer_id: str) -> Customer | None:
        rows = await self._fetch("SELECT * FROM customers WHERE id = ?", (customer_id,))
        return Customer(**rows[0]) if rows else None

    async def save_message_draft(self, customer_id: str, text: str) -> MessageDraft:
        draft = MessageDraft(
            id=f"D{uuid.uuid4().hex[:8]}",
            customer_id=customer_id,
            text=text,
            created_at=datetime.now(UTC),
        )
        await self._db.execute(
            "INSERT INTO message_drafts VALUES (?, ?, ?, ?)",
            (draft.id, draft.customer_id, draft.text, draft.created_at.isoformat()),
        )
        await self._db.commit()
        return draft

    async def message_drafts(self, limit: int) -> list[MessageDraft]:
        rows = await self._fetch(
            "SELECT * FROM message_drafts ORDER BY created_at DESC LIMIT ?", (limit,)
        )
        return [MessageDraft(**row) for row in rows]

    async def _fetch(self, sql: str, params: Any) -> list[dict[str, Any]]:
        async with self._db.execute(sql, params) as cursor:
            return [dict(row) for row in await cursor.fetchall()]

    async def _with_items(self, order_rows: list[dict[str, Any]]) -> list[Order]:
        if not order_rows:
            return []
        ids = [row["id"] for row in order_rows]
        # ponytail: one IN (...) query; batch it if a range can exceed SQLite's 32k variable limit.
        placeholders = ",".join("?" * len(ids))
        items: dict[str, list[OrderItem]] = {order_id: [] for order_id in ids}
        for row in await self._fetch(
            f"SELECT * FROM order_items WHERE order_id IN ({placeholders})", ids
        ):
            items[row.pop("order_id")].append(OrderItem(**row))
        return [_order(row, items) for row in order_rows]


def _order(row: dict[str, Any], items: dict[str, list[OrderItem]]) -> Order:
    return Order(
        id=row["id"],
        customer_id=row["customer_id"],
        status=OrderStatus(row["status"]),
        created_at=datetime.fromisoformat(row["created_at"]),
        items=items[row["id"]],
    )
