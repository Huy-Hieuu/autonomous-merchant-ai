// The receipt: one tool call and its result, rendered for the tool that produced it.
// Used by the conversation, the trace and the tool playground.

import { fmtDateTime, fmtDay, fmtInt, fmtMoney, h, icon, initials } from "./dom.js";

const LOW_STOCK = 20;
const STATUS_TONE = {
  paid: "positive", shipped: "positive", pending: "warning", cancelled: "negative", refunded: "negative",
};

export function statusPill(status) {
  return h("span", { class: `pill pill--${STATUS_TONE[status] ?? "info"}` }, status);
}

export function stockMeter(stock) {
  const tone = stock === 0 ? " meter--out" : stock <= LOW_STOCK ? " meter--low" : "";
  return h("span", { class: `meter${tone}`, title: stock === 0 ? "Out of stock" : `${stock} in stock` },
    h("span", { class: "meter__track" }, h("span", { class: "meter__fill", style: `width:${Math.min(100, (stock / 80) * 100)}%` })),
    h("span", { class: "meter__count" }, String(stock)));
}

/**
 * Build a receipt for a tool call.
 * `call` is `{ name, args, step?, data?, error?, pending? }`; `context` carries the currency
 * and earlier results of the same turn (so an update can show what the value was before).
 */
export function receipt(call, context = {}) {
  const state = call.pending ? "pending" : call.error ? "error" : "ok";
  const pill = { pending: ["", "running"], error: [" pill--negative", "error"], ok: [" pill--positive", "ok"] }[state];
  const args = Object.entries(call.args ?? {});
  const el = h("article", { class: `receipt receipt--${state}`, "aria-label": `Tool call ${call.name}` },
    h("header", { class: "receipt__head" },
      h("span", { class: `pill${pill[0]}` }, pill[1]),
      h("span", { class: "receipt__name" }, call.name),
      call.step && h("span", { class: "receipt__step" }, `step ${call.step}`)),
    args.length > 0 && h("dl", { class: "receipt__args" },
      args.map(([key, value]) => [h("dt", null, key), h("dd", null, typeof value === "string" ? value : JSON.stringify(value))])),
  );
  if (state === "pending") return el;
  el.append(h("hr", { class: "receipt__rule" }));
  if (state === "error") {
    el.append(h("p", { class: "receipt__error" }, call.error));
    return el;
  }
  el.append(resultBody(call, context),
    h("details", { class: "receipt__raw" },
      h("summary", null, icon("chevron", 12), "Raw JSON"),
      jsonBlock(call.data)));
  return el;
}

function resultBody(call, context) {
  const render = RENDERERS[call.name];
  if (!render || call.data == null || typeof call.data !== "object") return jsonBlock(call.data);
  if (Array.isArray(call.data) && call.data.length === 0) return h("p", { class: "receipt__none" }, "No results.");
  return render(call.data, context, call);
}

const RENDERERS = {
  sales_summary(data, { currency }) {
    const statuses = Object.entries(data.orders_by_status ?? {});
    const total = statuses.reduce((sum, [, count]) => sum + count, 0);
    return h("div", null,
      h("div", { class: "kpis" },
        kpi("Revenue", fmtMoney(data.revenue), currency),
        kpi("Orders", fmtInt(data.revenue_orders)),
        kpi("Avg order", fmtMoney(data.average_order_value))),
      total > 0 && h("div", { class: "split", role: "img", "aria-label": "Orders by status" },
        statuses.map(([status, count]) => h("i", { class: `s-${status}`, style: `flex:${count}` }))),
      total > 0 && h("div", { class: "legend" },
        statuses.map(([status, count]) => h("span", null, h("i", { class: `s-${status}` }), `${count} ${status}`))),
      h("p", { class: "id", style: "margin-top:10px" }, `${fmtDay(data.start_date)} to ${fmtDay(data.end_date)}`));
  },

  top_products(data) {
    const max = Math.max(...data.map((p) => Number(p.revenue)), 1);
    return h("div", { class: "bars" }, data.map((p) =>
      h("div", { class: "bar" },
        h("div", { class: "bar__top" },
          h("span", { class: "bar__name" }, p.name),
          h("span", { class: "bar__value" }, h("small", null, `${fmtInt(p.units)} sold`), fmtMoney(p.revenue))),
        h("div", { class: "bar__track" }, h("span", { class: "bar__fill", style: `width:${(Number(p.revenue) / max) * 100}%` })))));
  },

  search_products(data) {
    return h("div", { class: "rows" }, data.map((p) =>
      h("div", { class: "row" },
        h("div", { class: "row__main" }, h("span", null, p.name), h("span", { class: "id" }, p.id)),
        h("div", { class: "row__side" }, fmtMoney(p.price), stockMeter(p.stock)))));
  },

  find_orders(data) {
    return h("div", { class: "rows" }, data.map((o) =>
      h("div", { class: "row" },
        h("div", { class: "row__main" }, h("span", { class: "mono" }, o.order_id), statusPill(o.status)),
        h("div", { class: "row__side" }, h("span", { class: "subtle" }, fmtDateTime(o.created_at)), fmtMoney(o.total)),
        h("div", { class: "row__sub" }, o.items.join(", ")))));
  },

  search_customers(data) {
    return h("div", { class: "rows" }, data.map((c) =>
      h("div", { class: "row" },
        h("div", { class: "row__main" }, h("span", { class: "avatar" }, initials(c.name)), h("span", null, c.name), h("span", { class: "id" }, c.id)),
        h("div", { class: "row__side subtle" }, c.phone),
        h("div", { class: "row__sub mono" }, c.email))));
  },

  update_product(data, { currency, earlier = [] }) {
    const before = earlier.flatMap((call) => (call.name === "search_products" && Array.isArray(call.data) ? call.data : []))
      .find((p) => p.id === data.id);
    const value = (label, now, was, format, unit) => {
      const changed = was != null && String(was) !== String(now);
      return h("div", null,
        h("div", { class: "eyebrow" }, label),
        h("div", { class: `change__value${changed ? " change__value--new" : ""}` },
          changed && h("s", null, format(was)), format(now), unit && h("small", { class: "id", style: "margin-left:4px" }, unit)));
    };
    return h("div", { class: "change" },
      h("div", { class: "change__title" }, data.name, " ", h("span", { class: "id" }, data.id)),
      h("div", { class: "change__grid" },
        value("Price", data.price, before?.price, fmtMoney, currency),
        value("Stock", data.stock, before?.stock, fmtInt)));
  },

  draft_customer_message(data) {
    return draftCard({ name: data.to, text: data.text, id: data.draft_id });
  },
};

export function draftCard({ name, email, text, id, createdAt }) {
  return h("div", { class: "draft" },
    h("div", { class: "draft__head" },
      h("div", { class: "draft__to" },
        h("span", { class: "avatar" }, initials(name)),
        h("div", null,
          h("div", { class: "draft__name" }, `To ${name}`),
          email && h("div", { class: "draft__mail" }, email))),
      h("span", { class: "stamp" }, "Not sent")),
    h("div", { class: "draft__text" }, text),
    h("div", { class: "draft__foot" },
      h("span", null, `draft ${id}`),
      h("span", null, createdAt ? fmtDateTime(createdAt) : "saved for your review")));
}

function kpi(label, value, unit) {
  return h("div", { class: "kpi" },
    h("div", { class: "eyebrow" }, label),
    h("div", { class: "kpi__value" }, value, unit && h("small", null, unit)));
}

const JSON_TOKEN = /("(?:[^"\\]|\\.)*")(\s*:)?|\b-?\d+(?:\.\d+)?\b|\b(?:true|false|null)\b/g;

/** Pretty-printed JSON with keys, strings and numbers tinted. */
export function jsonBlock(value) {
  const text = typeof value === "string" ? value : JSON.stringify(value, null, 2);
  const pre = h("pre", { class: "code" });
  let last = 0;
  for (const match of text.matchAll(JSON_TOKEN)) {
    pre.append(text.slice(last, match.index));
    if (match[2]) pre.append(h("span", { class: "k" }, match[1]), match[2]);
    else if (match[1]) pre.append(match[1]);
    else pre.append(h("span", { class: "n" }, match[0]));
    last = match.index + match[0].length;
  }
  pre.append(text.slice(last));
  return pre;
}
