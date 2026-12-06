// Shop: the data behind every answer, read through the same tools the assistant uses.

import { loadDrafts, runTool } from "../api.js";
import { clear, emptyState, errorCard, fmtDateTime, fmtMoney, h, icon, initials, skeleton } from "../dom.js";
import { draftCard, statusPill, stockMeter } from "../receipts.js";
import { prefill } from "./ask.js";

const STATUSES = ["pending", "paid", "shipped", "cancelled", "refunded"];

function askAbout(text) {
  prefill(text);
  location.hash = "#/ask";
}

const askButton = (label, text) =>
  h("button", { class: "btn btn--ghost btn--sm", type: "button", onclick: () => askAbout(text) }, label, icon("arrow", 14));

const TABS = {
  catalog: {
    label: "Catalog",
    tool: "search_products",
    filters: (state) => [
      searchInput(state, "Search name or category"),
      select(state, "sort_by", [["name", "Sort by name"], ["stock", "Lowest stock first"], ["price", "Lowest price first"]]),
    ],
    args: (state) => ({ query: state.query ?? "", sort_by: state.sort_by ?? "name", limit: 50 }),
    empty: { glyph: "box", title: "No products match", text: "Try a different name or category." },
    columns: ["Product", ["Category", "hide-sm"], ["Price", "r"], "Stock", ["", "hide-md hide-sm"]],
    row: (p) => [
      h("td", { class: "strong" }, p.name, " ", h("span", { class: "id" }, p.id)),
      h("td", { class: "hide-sm" }, h("span", { class: "chip" }, p.category)),
      h("td", { class: "r num nowrap" }, fmtMoney(p.price)),
      h("td", null, stockMeter(p.stock)),
      h("td", { class: "r hide-md hide-sm" }, askButton("Restock", `Restock ${p.name} to 40`)),
    ],
  },
  orders: {
    label: "Orders",
    tool: "find_orders",
    filters: (state) => [select(state, "status", [["", "All statuses"], ...STATUSES.map((s) => [s, s[0].toUpperCase() + s.slice(1)])])],
    args: (state) => ({ ...(state.status ? { status: state.status } : {}), limit: 50 }),
    lookup: async () => {
      const { data } = await runTool("search_customers", { query: "", limit: 20 });
      return new Map((data ?? []).map((customer) => [customer.id, customer.name]));
    },
    empty: { glyph: "box", title: "No orders here", text: "No order has this status right now." },
    columns: ["Order", ["Placed", "hide-sm"], "Customer", "Status", ["Items", "hide-sm"], ["Total", "r"], ["", "hide-md hide-sm"]],
    row: (o, names) => [
      h("td", { class: "mono nowrap" }, o.order_id),
      h("td", { class: "nowrap muted hide-sm" }, fmtDateTime(o.created_at)),
      h("td", { class: "nowrap" }, names.get(o.customer_id) ?? "", " ", h("span", { class: "id hide-md hide-sm" }, o.customer_id)),
      h("td", null, statusPill(o.status)),
      h("td", { class: "wrap hide-sm" }, o.items.join(", ")),
      h("td", { class: "r num strong nowrap" }, fmtMoney(o.total)),
      h("td", { class: "r hide-md hide-sm" }, askButton("Ask", `Where is order ${o.order_id}?`)),
    ],
  },
  customers: {
    label: "Customers",
    tool: "search_customers",
    filters: (state) => [searchInput(state, "Search name or email")],
    args: (state) => ({ query: state.query ?? "", limit: 20 }),
    empty: { glyph: "ask", title: "No customers match", text: "Try a different name or email." },
    columns: ["Customer", "Email", ["Phone", "hide-sm"], ["", "hide-md hide-sm"]],
    row: (c) => [
      h("td", { class: "strong" }, h("span", { style: "display:flex;align-items:center;gap:10px" },
        h("span", { class: "avatar hide-sm" }, initials(c.name)), c.name, h("span", { class: "id hide-sm" }, c.id))),
      h("td", { class: "mono" }, c.email),
      h("td", { class: "mono nowrap hide-sm" }, c.phone),
      h("td", { class: "r hide-md hide-sm" }, askButton("Draft a message", `Draft a message to ${c.name} about their latest order`)),
    ],
  },
  drafts: { label: "Drafts" },
};

export function mount(view, [tabId], meta) {
  const id = tabId in TABS ? tabId : "catalog";
  const tab = TABS[id];
  const state = { reload: () => load() };
  const content = h("div");
  let latest = 0;

  clear(view, h("div", { class: "page" }, h("div", { class: "page__inner" },
    h("header", { class: "page__head" },
      h("div", null,
        h("h1", { class: "page__title" }, "Shop"),
        h("p", { class: "page__lede" },
          `The data behind every answer at ${meta.merchant.name}. `,
          "The assistant reads and changes it only through its tools, and this page calls the same ones."))),
    h("div", { class: "section" },
      h("div", { class: "toolbar" },
        h("nav", { class: "tabs", "aria-label": "Shop data" }, Object.entries(TABS).map(([key, t]) =>
          h("a", { class: "tabs__tab", href: `#/shop/${key}`, "aria-current": key === id && "page" }, t.label))),
        tab.filters?.(state),
        h("span", { class: "chip chip--mono chip--outline" }, tab.tool ? `via ${tab.tool}` : "GET /v1/drafts")),
      content))));

  async function load() {
    const ticket = ++latest;
    if (!content.firstChild) clear(content, h("div", { class: "card" }, skeleton(7, 20)));
    try {
      const body = tab.tool ? await table(tab, state) : await drafts();
      if (ticket === latest) clear(content, body);
    } catch (error) {
      if (ticket === latest) clear(content, errorCard(error.message, load));
    }
  }
  load();
}

async function table(tab, state) {
  const [{ data, error }, extra] = await Promise.all([runTool(tab.tool, tab.args(state)), tab.lookup?.()]);
  if (error) throw new Error(error);
  if (data.length === 0) return h("div", { class: "card" }, emptyState(tab.empty));
  return h("div", { class: "card card--flush" }, h("div", { class: "table-wrap" },
    h("table", { class: "data-table" },
      h("thead", null, h("tr", null, tab.columns.map((column) =>
        Array.isArray(column) ? h("th", { class: column[1] }, column[0]) : h("th", null, column)))),
      h("tbody", null, data.map((item) => h("tr", null, tab.row(item, extra)))))));
}

async function drafts() {
  const found = await loadDrafts();
  if (found.length === 0) {
    return h("div", { class: "card" }, emptyState({
      glyph: "draft",
      title: "No drafts yet",
      text: "When you ask the assistant to write to a customer, the message lands here. Nothing is ever sent for you.",
      action: h("button", { class: "btn btn--secondary", type: "button", onclick: () => askAbout("Draft a message to Riley Chen about her latest order") }, "Draft one in Ask", icon("arrow", 16)),
    }));
  }
  return h("div", { class: "drafts" }, found.map((d) =>
    h("div", { class: "card" }, draftCard({ name: d.customer_name, email: d.customer_email, text: d.text, id: d.id, createdAt: d.created_at }))));
}

function searchInput(state, placeholder) {
  let timer;
  return h("input", { class: "input input--search", type: "search", placeholder, "aria-label": placeholder, oninput: (event) => {
    state.query = event.target.value.trim();
    clearTimeout(timer);
    timer = setTimeout(state.reload, 180);
  } });
}

function select(state, key, options) {
  return h("select", { class: "input", style: "width:auto", "aria-label": options[0][1], onchange: (event) => {
    state[key] = event.target.value;
    state.reload();
  } }, options.map(([value, label]) => h("option", { value }, label)));
}
