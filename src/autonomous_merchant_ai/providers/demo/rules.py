"""Keyword rules that stand in for a tool-calling model in the offline demo.

The tool calls and their results are real. Only the planning and the wording are canned,
so the whole stack can be tried without an API key. Connect a real model for open questions.
"""

import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any

Call = tuple[str, dict[str, Any]]


@dataclass(frozen=True)
class ToolRun:
    """One tool call of the current turn with its parsed JSON result (or its error text)."""

    name: str
    arguments: dict[str, Any]
    result: Any
    is_error: bool = False


@dataclass(frozen=True)
class Step:
    """What the model does next: say something, call tools, or both."""

    text: str = ""
    calls: tuple[Call, ...] = ()


@dataclass(frozen=True)
class Scene:
    """Facts a real model would read from the system prompt."""

    today: date
    currency: str = "USD"
    shop: str = "the shop"


HELP = (
    "I can look up sales, orders, products and customers, change a price or stock count, "
    "and draft customer messages. Try one of these:\n\n"
    '- "How were sales in the last 7 days? And my top 3 products?"\n'
    '- "Which products are low on stock?"\n'
    '- "Where is order O0042?"\n'
    '- "Set the price of Ceramic Mug to 13.50"\n'
    '- "Draft a message to Riley Chen about her latest order"\n\n'
    "This is the offline demo model, so it follows keyword rules. "
    "Connect a real model to ask anything."
)

_STATUSES = ("pending", "paid", "shipped", "cancelled", "refunded")
_NAME = r"[A-Z][a-z]+(?: [A-Z][a-z]+)?"
_NOT_NAMES = {"I", "Draft", "Order", "Orders", "Customer", "Customers", "Hi", "Hello", "Thanks"}
_FOLLOW_UP = re.compile(r"^\s*(and|what about|how about|same for|now)\b", re.I)
_RANGE_WORDS = re.compile(r"\b(today|yesterday|days?|weeks?|months?)\b", re.I)


def _matches(pattern: str) -> Callable[[str], bool]:
    compiled = re.compile(pattern, re.I)
    return lambda text: compiled.search(text) is not None


_is_draft = _matches(r"\b(draft|write|compose|notify|tell|send|let \w+ know)\b")
_is_update = _matches(
    r"\b(set|change|update|raise|lower|increase|decrease|reduce|restock)\b.*\d|\d.*\brestock\b"
)
_is_order = _matches(r"\borders?\b|\bO\d{4}\b")
_is_sales = _matches(
    r"\b(sales|revenue|sold|earn(ed)?|top|best|popular|selling|sellers?)\b|how did we do"
)
_is_stock = _matches(r"\b(stock|inventory|running low|run(ning)? out|sold out)\b")
_is_customer = _matches(r"\b(customers?|contact|phone|who is)\b")
_is_product = _matches(r"\b(products?|catalog|price|cost|how much|menu|items?)\b")
_wants_top = _matches(r"\b(top|best|popular|selling|sellers?)\b")
_wants_summary = _matches(r"\b(sales|revenue|sold|earn(ed)?)\b|how (did|was|were)")


def intent(question: str) -> str:
    """The workflow a message asks for, or 'help' when no rule matches."""
    if _is_draft(question):
        return "draft"
    if _is_update(question):
        return "update"
    if _is_sales(question):
        return "sales"
    if _is_order(question):
        return "order"
    if _is_stock(question):
        return "stock"
    if _is_customer(question):
        return "customer"
    if _is_product(question):
        return "product"
    return "help"


def is_follow_up(question: str) -> bool:
    """A message that only makes sense with the one before it, e.g. "And the last 30 days?"."""
    return intent(question) == "help" and bool(
        _FOLLOW_UP.search(question) or _RANGE_WORDS.search(question)
    )


def pick_tools(question: str) -> str:
    """The router's answer: comma-separated tool names, "none", or "unsure" (offer all)."""
    if is_follow_up(question):
        return "unsure"
    match intent(question):
        case "draft":
            return "search_customers, find_orders, draft_customer_message"
        case "update":
            return "search_products, update_product"
        case "order":
            return "find_orders, search_customers"
        case "sales":
            names = [
                name
                for name, wanted in (
                    ("sales_summary", _wants_summary(question) or not _wants_top(question)),
                    ("top_products", _wants_top(question)),
                )
                if wanted
            ]
            return ", ".join(names)
        case "stock" | "product":
            return "search_products"
        case "customer":
            return "search_customers"
        case _:
            return "none"


def next_step(question: str, runs: Sequence[ToolRun], scene: Scene) -> Step:
    """Decide the next step of a turn from the question and the tool results so far."""
    failed = next((run for run in runs if run.is_error), None)
    if failed is not None:
        return Step(f"I could not finish that. The `{failed.name}` tool said: {failed.result}")
    match intent(question):
        case "draft":
            return _draft(question, runs, scene)
        case "update":
            return _update(question, runs, scene)
        case "order":
            return _order(question, runs, scene)
        case "sales":
            return _sales(question, runs, scene)
        case "stock":
            return _stock(runs)
        case "customer":
            return _customer(question, runs)
        case "product":
            return _product(question, runs, scene)
        case _:
            return Step(HELP)


# --- sales ---------------------------------------------------------------------------------


def date_range(question: str, today: date) -> tuple[date, date, str]:
    """The last date phrase in the question as inclusive days plus a label. Default: 7 days."""
    found: tuple[int, date, date, str] | None = None

    def keep(match: re.Match[str] | None, start: date, end: date, label: str) -> None:
        nonlocal found
        if match and (found is None or match.start() > found[0]):
            found = (match.start(), start, end, label)

    q = question.lower()
    monday = today - timedelta(days=today.weekday())
    month_start = today.replace(day=1)
    last_month_end = month_start - timedelta(days=1)
    yesterday = today - timedelta(days=1)
    for match in re.finditer(r"\b(?:last|past) (\d+) (day|week|month)s?\b", q):
        days = int(match[1]) * {"day": 1, "week": 7, "month": 30}[match[2]]
        days = max(1, min(days, 366))
        keep(match, today - timedelta(days=days - 1), today, f"in the last {days} days")
    keep(re.search(r"\btoday\b", q), today, today, "today")
    keep(re.search(r"\byesterday\b", q), yesterday, yesterday, "yesterday")
    keep(re.search(r"\bthis week\b", q), monday, today, "this week")
    keep(
        re.search(r"\blast week\b", q),
        monday - timedelta(days=7),
        monday - timedelta(days=1),
        "last week",
    )
    keep(re.search(r"\bthis month\b", q), month_start, today, "this month")
    keep(
        re.search(r"\blast month\b", q),
        last_month_end.replace(day=1),
        last_month_end,
        "last month",
    )
    if found is None:
        return today - timedelta(days=6), today, "in the last 7 days"
    return found[1], found[2], found[3]


def _sales(question: str, runs: Sequence[ToolRun], scene: Scene) -> Step:
    start, end, label = date_range(question, scene.today)
    want_top = _wants_top(question)
    want_summary = _wants_summary(question) or not want_top
    if not runs:
        days = {"start_date": start.isoformat(), "end_date": end.isoformat()}
        limit = re.search(r"\b(?:top|best) (\d+)\b", question, re.I)
        calls: list[Call] = []
        if want_summary:
            calls.append(("sales_summary", days))
        if want_top:
            calls.append(("top_products", {**days, "limit": int(limit[1]) if limit else 5}))
        return Step(calls=tuple(calls))
    parts = []
    summary = _result(runs, "sales_summary")
    if summary is not None:
        pending = summary["orders_by_status"].get("pending", 0)
        parts.append(
            f"Revenue {label} was **{summary['revenue']} {scene.currency}** from "
            f"**{summary['revenue_orders']} orders**, an average of "
            f"{summary['average_order_value']} {scene.currency} per order."
            + (f" {pending} more are pending and not counted yet." if pending else "")
        )
    top = _result(runs, "top_products")
    if top is not None:
        names = [f"**{p['name']}** ({p['revenue']}, {p['units']} sold)" for p in top]
        parts.append(
            f"Top products {label}: {_join(names)}." if names else f"Nothing was sold {label}."
        )
    return Step(" ".join(parts))


# --- catalog -------------------------------------------------------------------------------


def _stock(runs: Sequence[ToolRun]) -> Step:
    if not runs:
        return Step(calls=(("search_products", {"sort_by": "stock", "limit": 5}),))
    products = runs[0].result
    lines = [
        f"- **{p['name']}**: " + (f"{p['stock']} left" if p["stock"] else "out of stock")
        for p in products
    ]
    first = products[0]["name"] if products else "a product"
    return Step(
        "These products have the lowest stock:\n\n"
        + "\n".join(lines)
        + f'\n\nTo refill one, ask for example "Restock {first} to 40".'
    )


_UPDATE_TARGETS = (
    r"(?:price|stock) (?:of|for|on) (?:the |our )?(?P<name>.+?) (?:to|at)\b",
    r"\brestock (?:the |our )?(?P<name>.+?) (?:to|at|with)\b",
    r"\b(?:set|change|update|raise|lower|increase|decrease|reduce) (?:the |our )?"
    r"(?P<name>.+?)(?:'s)? (?:price|stock)\b",
)


def _update(question: str, runs: Sequence[ToolRun], scene: Scene) -> Step:
    target = next(
        (m["name"].strip() for p in _UPDATE_TARGETS if (m := re.search(p, question, re.I))), None
    )
    value = re.search(r"\b(?:to|at|with) \$?(\d+(?:\.\d{1,2})?)\b", question, re.I)
    if target is None or value is None:
        return Step(
            "Tell me the product and the new value, for example "
            '"Set the price of Ceramic Mug to 13.50" or "Restock Cold Brew Bottle to 60".'
        )
    if not runs:
        return Step(calls=(("search_products", {"query": target, "limit": 5}),))
    found = runs[0].result
    exact = [p for p in found if p["name"].lower() == target.lower()]
    if len(exact) == 1:
        found = exact
    if not found:
        return Step(f'I could not find a product matching "{target}". Nothing was changed.')
    if len(found) > 1:
        names = _join([f"**{p['name']}**" for p in found], last="or")
        return Step(f'"{target}" matches {names}. Which one do you mean? Nothing was changed.')
    before = found[0]
    is_price = re.search(r"\bprice\b", question, re.I) is not None
    if len(runs) == 1:
        change: dict[str, Any] = (
            {"price": f"{float(value[1]):.2f}"} if is_price else {"stock": int(float(value[1]))}
        )
        return Step(calls=(("update_product", {"product_id": before["id"], **change}),))
    after = runs[1].result
    if is_price:
        return Step(
            f"Done. **{after['name']}** now costs **{after['price']} {scene.currency}** "
            f"(was {before['price']}). Stock is unchanged at {after['stock']}."
        )
    return Step(
        f"Done. **{after['name']}** now has **{after['stock']} in stock** "
        f"(was {before['stock']}). The price is unchanged at {after['price']} {scene.currency}."
    )


_PRODUCT_QUERIES = (
    r"(?:price|cost) of (?:the |our |a )?(?P<q>[\w' -]+)",
    r"how much (?:is|are|does|do) (?:the |our |a )?(?P<q>[\w' -]+?)(?: cost)?[?.!]*$",
    r"(?:have|sell|find|search for|show me|show) (?:the |our |any |all )?(?P<q>[\w' -]+?)"
    r"(?: products?| items?)?[?.!]*$",
)


def _product(question: str, runs: Sequence[ToolRun], scene: Scene) -> Step:
    if not runs:
        query = next(
            (
                m["q"].strip()
                for pattern in _PRODUCT_QUERIES
                if (m := re.search(pattern, question, re.I))
            ),
            "",
        )
        if query.lower() in {"products", "product", "catalog", "menu", "items", "everything"}:
            query = ""
        return Step(calls=(("search_products", {"query": query, "limit": 10}),))
    products = runs[0].result
    if not products:
        return Step(f'No product matches "{runs[0].arguments.get("query", "")}".')
    lines = [
        f"- **{p['name']}** ({p['category']}): {p['price']} {scene.currency}, {p['stock']} in stock"
        for p in products
    ]
    return Step("\n".join(lines))


# --- orders and customers ------------------------------------------------------------------


def person(question: str) -> str | None:
    """A customer name in the message: capitalised words, else the word after to/for."""
    rest = question.split(" ", 1)[-1]  # the first word is capitalised whatever it is
    for match in re.finditer(_NAME, rest):
        if match[0].split()[0] not in _NOT_NAMES:
            return match[0]
    loose = re.search(r"\b(?:to|for|customer) ([a-z]{2,})\b", question)
    if loose and loose[1] not in {"the", "a", "an", "my", "our", "all", "her", "his", "their"}:
        return loose[1]
    return None


def _order(question: str, runs: Sequence[ToolRun], scene: Scene) -> Step:
    order_id = re.search(r"\bO(\d{4})\b|\border #?(\d{1,4})\b", question, re.I)
    if order_id:
        wanted = f"O{int(order_id[1] or order_id[2]):04d}"
        if not runs:
            return Step(calls=(("find_orders", {"order_id": wanted}),))
        if not runs[0].result:
            return Step(f"I could not find order {wanted}.")
        order = runs[0].result[0]
        if len(runs) == 1:
            return Step(calls=(("search_customers", {"query": order["customer_id"], "limit": 1}),))
        buyer = runs[1].result[0]["name"] if runs[1].result else order["customer_id"]
        return Step(
            f"Order **{order['order_id']}** is **{order['status']}**. "
            f"{buyer} placed it on {_when(order['created_at'])} for "
            f"{order['total']} {scene.currency}: {_join(order['items'])}."
        )
    name = person(question)
    filters: dict[str, Any] = {"limit": 5}
    title = "The latest orders"
    status = next((s for s in _STATUSES if re.search(rf"\b{s}\b", question, re.I)), None)
    if status:
        filters["status"] = status
        title = f"The latest {status} orders"
    if name:
        if not runs:
            return Step(calls=(("search_customers", {"query": name, "limit": 5}),))
        customer, problem = _one_customer(name, runs[0].result)
        if customer is None:
            return Step(problem)
        if len(runs) == 1:
            return Step(calls=(("find_orders", {"customer_id": customer["id"], **filters}),))
        title += f" from {customer['name']}"
    elif not runs:
        return Step(calls=(("find_orders", filters),))
    orders = runs[-1].result
    if not orders:
        return Step(f"{title}: none found.")
    rows = [
        f"| {o['order_id']} | {_when(o['created_at'])} | {o['status']} | {o['total']} | "
        f"{', '.join(o['items'])} |"
        for o in orders
    ]
    table = "| Order | Placed | Status | Total | Items |\n|---|---|---|---|---|\n" + "\n".join(rows)
    return Step(f"{title}:\n\n{table}")


def _customer(question: str, runs: Sequence[ToolRun]) -> Step:
    name = person(question) or ""
    if not runs:
        return Step(calls=(("search_customers", {"query": name, "limit": 8}),))
    customers = runs[0].result
    if not customers:
        return Step(f'No customer matches "{name}".')
    lines = [f"- **{c['name']}** ({c['id']}): {c['email']}, {c['phone']}" for c in customers]
    return Step("\n".join(lines))


_ORDER_NEWS = {
    "shipped": "good news: your order {id} ({items}) has shipped and is on its way.",
    "paid": "your order {id} ({items}) is confirmed and we are preparing it now.",
    "pending": "we are holding order {id} ({items}) for you. It is waiting for payment.",
    "cancelled": "your order {id} was cancelled. Reply to this message if that was a mistake.",
    "refunded": "the refund for your order {id} has been issued.",
}
_SECOND_PERSON = (
    (r"\b(?:she|he) is\b", "you are"),
    (r"\bthey are\b", "you are"),
    (r"\b(?:she|he) has\b", "you have"),
    (r"\b(?:she|he|they)\b", "you"),
    (r"\b(?:her|his|their)\b", "your"),
    (r"\b(?:him|them)\b", "you"),
)


def _draft(question: str, runs: Sequence[ToolRun], scene: Scene) -> Step:
    name = person(question)
    if name is None:
        return Step('Who is the message for? For example "Draft a message to Riley Chen ...".')
    if not runs:
        return Step(calls=(("search_customers", {"query": name, "limit": 5}),))
    customer, problem = _one_customer(name, runs[0].result)
    if customer is None:
        return Step(problem)
    about_order = re.search(r"\border\b", question, re.I) is not None
    if about_order and len(runs) == 1:
        return Step(calls=(("find_orders", {"customer_id": customer["id"], "limit": 1}),))
    saved = _result(runs, "draft_customer_message")
    if saved is None:
        orders = _result(runs, "find_orders") or []
        message = _compose(question, name, customer["name"].split()[0], orders, scene)
        arguments = {"customer_id": customer["id"], "message": message}
        return Step(calls=(("draft_customer_message", arguments),))
    return Step(
        f"I saved a draft for **{saved['to']}** ({customer['email']}). "
        "It has **not been sent**: review it under Shop > Drafts and send it yourself.\n\n"
        f"> {saved['text']}"
    )


def _compose(question: str, name: str, first: str, orders: list[Any], scene: Scene) -> str:
    sign_off = f"Thank you for shopping with {scene.shop}!"
    if orders:
        order = orders[0]
        news = _ORDER_NEWS[order["status"]].format(
            id=order["order_id"], items=", ".join(order["items"])
        )
        return f"Hi {first}, {news} {sign_off}"
    after_name = question.split(name, 1)[-1]
    topic = re.search(r"\b(that|about|saying)\b\s+(.+?)[.!?]*$", after_name, re.I)
    if topic is None:
        return f"Hi {first}, thank you for being a customer. Reply here if you need anything."
    clause = topic[2]
    for pattern, replacement in _SECOND_PERSON:
        clause = re.sub(pattern, replacement, clause, flags=re.I)
    lead = "a quick note about" if topic[1].lower() == "about" else "just letting you know that"
    return f"Hi {first}, {lead} {clause}. {sign_off}"


def _one_customer(name: str, found: list[Any]) -> tuple[Any, str]:
    """The single matching customer, or None with the reason to tell the merchant."""
    if not found:
        return None, f'I could not find a customer matching "{name}".'
    if len(found) > 1:
        names = _join([f"**{c['name']}**" for c in found], last="or")
        return None, f'"{name}" matches {names}. Which one do you mean?'
    return found[0], ""


# --- helpers -------------------------------------------------------------------------------


def _result(runs: Sequence[ToolRun], name: str) -> Any:
    return next((run.result for run in runs if run.name == name), None)


def _join(items: Sequence[str], last: str = "and") -> str:
    if len(items) <= 1:
        return "".join(items)
    return f"{', '.join(items[:-1])} {last} {items[-1]}"


def _when(iso: str) -> str:
    return iso[:16].replace("T", " ")
