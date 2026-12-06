// Small DOM helpers. Everything is built with createElement and text nodes, never innerHTML
// with data, so tool output and model text cannot inject markup.

const PROPS = new Set(["value", "checked", "disabled", "hidden", "open", "selected", "textContent"]);

export function h(tag, props, ...children) {
  const el = document.createElement(tag);
  for (const [key, value] of Object.entries(props ?? {})) {
    if (value == null || value === false) continue;
    if (key === "class") el.className = value;
    else if (key.startsWith("on")) el.addEventListener(key.slice(2), value);
    else if (PROPS.has(key)) el[key] = value;
    else el.setAttribute(key, value === true ? "" : value);
  }
  el.append(...children.flat(Infinity).filter((child) => child != null && child !== false));
  return el;
}

// Stroke icons on a 24px grid. Static markup, safe to parse.
const ICONS = {
  ask: '<path d="M4 5h16v11H9l-5 4z"/>',
  shop: '<path d="M4 9l1.5-5h13L20 9M4 9v11h16V9M4 9h16M9 20v-6h6v6"/>',
  models: '<circle cx="6" cy="6" r="2.5"/><circle cx="6" cy="18" r="2.5"/><circle cx="18" cy="12" r="2.5"/><path d="M8.5 6h3a4 4 0 0 1 4 4M8.5 18h3a4 4 0 0 0 4-4"/>',
  tools: '<path d="M14.5 6.5a4 4 0 0 0-5.3 5.3L4 17l3 3 5.2-5.2a4 4 0 0 0 5.3-5.3L15 12l-3-3z"/>',
  sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
  moon: '<path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5z"/>',
  up: '<path d="M12 19V5M6 11l6-6 6 6"/>',
  stop: '<rect x="7" y="7" width="10" height="10" rx="2"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  arrow: '<path d="M5 12h14M13 6l6 6-6 6"/>',
  chevron: '<path d="M9 6l6 6-6 6"/>',
  refresh: '<path d="M20 11a8 8 0 0 0-14.3-4.3L4 8.5M4 4v4.5h4.5M4 13a8 8 0 0 0 14.3 4.3L20 15.5M20 20v-4.5h-4.5"/>',
  alert: '<path d="M12 4l9 16H3zM12 10v4M12 17v.5"/>',
  close: '<path d="M6 6l12 12M18 6L6 18"/>',
  trace: '<path d="M6 4v16M6 6h6M6 12h10M6 18h6"/><circle cx="14" cy="6" r="1.5"/><circle cx="18" cy="12" r="1.5"/><circle cx="14" cy="18" r="1.5"/>',
  draft: '<path d="M4 6h16v12H4zM4 7l8 6 8-6"/>',
  box: '<path d="M4 8l8-4 8 4v8l-8 4-8-4zM4 8l8 4 8-4M12 12v8"/>',
  play: '<path d="M8 5l11 7-11 7z"/>',
  external: '<path d="M14 5h5v5M19 5l-8 8M11 6H5v13h13v-6"/>',
};

export function icon(name, size = 18) {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("width", size);
  svg.setAttribute("height", size);
  svg.setAttribute("aria-hidden", "true");
  svg.classList.add("icon");
  svg.innerHTML = ICONS[name];
  return svg;
}

export function clear(el, ...children) {
  el.replaceChildren(...children.flat(Infinity).filter(Boolean));
  return el;
}

const money = new Intl.NumberFormat("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const integer = new Intl.NumberFormat("en-US");
const dayTime = new Intl.DateTimeFormat("en-US", {
  month: "short", day: "numeric", hour: "2-digit", minute: "2-digit", hour12: false, timeZone: "UTC",
});
const day = new Intl.DateTimeFormat("en-US", { month: "short", day: "numeric", timeZone: "UTC" });

export const fmtMoney = (value) => money.format(Number(value));
export const fmtInt = (value) => integer.format(value);
export const fmtDateTime = (iso) => dayTime.format(new Date(iso));
export const fmtDay = (iso) => day.format(new Date(iso));
export const fmtSeconds = (ms) => (ms < 950 ? `${Math.round(ms)} ms` : `${(ms / 1000).toFixed(1)} s`);

export function fmtCost(usd) {
  if (!usd) return "$0.00";
  return usd < 0.01 ? `$${usd.toFixed(4)}` : `$${usd.toFixed(2)}`;
}

export function initials(name) {
  return name.split(/\s+/).map((part) => part[0]).slice(0, 2).join("").toUpperCase();
}

/** A block of skeleton lines, sized like the content it stands in for. */
export function skeleton(lines = 3, height = 16) {
  const widths = ["92%", "76%", "84%", "60%", "88%", "70%"];
  return h("div", { class: "skeleton-stack", style: "display:flex;flex-direction:column;gap:12px", "aria-busy": "true" },
    Array.from({ length: lines }, (_, i) =>
      h("span", { class: "skeleton", style: `height:${height}px;width:${widths[i % widths.length]}` })),
  );
}

export function emptyState({ glyph, title, text, action }) {
  return h("div", { class: "empty" }, icon(glyph, 40), h("p", { class: "empty__title" }, title),
    h("p", { class: "empty__text" }, text), action);
}

export function errorCard(message, onRetry) {
  return h("div", { class: "error-card", role: "alert" },
    icon("alert", 20),
    h("div", { class: "error-card__body" },
      h("div", { class: "error-card__title" }, "That did not work"),
      h("div", null, message)),
    onRetry && h("button", { class: "btn btn--secondary btn--sm", type: "button", onclick: onRetry }, icon("refresh", 16), "Retry"),
  );
}
