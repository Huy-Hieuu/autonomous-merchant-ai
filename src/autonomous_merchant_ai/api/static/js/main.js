// Boot, navigation and theme. Each section is a view module with `mount(view, params, meta)`.

import { loadMeta } from "./api.js";
import { clear, errorCard, h, icon, skeleton } from "./dom.js";
import * as ask from "./views/ask.js";
import * as models from "./views/models.js";
import * as shop from "./views/shop.js";
import * as tools from "./views/tools.js";

const REPO = "https://github.com/Huy-Hieuu/autonomous-merchant-ai";
const SECTIONS = [
  { id: "ask", label: "Ask", glyph: "ask", view: ask },
  { id: "shop", label: "Shop", glyph: "shop", view: shop },
  { id: "models", label: "Models", glyph: "models", view: models },
  { id: "tools", label: "Tools", glyph: "tools", view: tools },
];

const view = document.getElementById("view");
let meta = null;
let unmount = null;

function route() {
  const [id, ...params] = location.hash.replace(/^#\/?/, "").split("/").filter(Boolean).map(decodeURIComponent);
  const section = SECTIONS.find((s) => s.id === id) ?? SECTIONS[0];
  for (const link of document.querySelectorAll("[data-section]")) {
    if (link.dataset.section === section.id) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  }
  document.title = `${section.label} · Merchant AI`;
  unmount?.();
  unmount = section.view.mount(view, params, meta) ?? null;
}

function themeToggle() {
  const button = h("button", { class: "btn btn--ghost btn--icon theme-toggle", type: "button", onclick: () => {
    const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = next;
    localStorage.setItem("amai-theme", next);
    for (const toggle of document.querySelectorAll(".theme-toggle")) paint(toggle);
  } });
  const paint = (el) => {
    const dark = document.documentElement.dataset.theme === "dark";
    el.setAttribute("aria-label", dark ? "Switch to light theme" : "Switch to dark theme");
    clear(el, icon(dark ? "sun" : "moon", 18));
  };
  paint(button);
  return button;
}

function renderChrome() {
  const link = (cls) => (section) =>
    h("a", { class: cls, href: `#/${section.id}`, "data-section": section.id }, icon(section.glyph, cls === "nav__item" ? 18 : 22), section.label);
  clear(document.getElementById("nav"), SECTIONS.map(link("nav__item")));
  clear(document.getElementById("tabbar"), SECTIONS.map(link("tabbar__item")));
  clear(document.getElementById("phone-bar"),
    h("a", { class: "brand", href: "#/ask" },
      document.querySelector(".rail .brand__mark").cloneNode(true),
      h("span", { class: "brand__text" },
        h("span", { class: "brand__name" }, "Merchant AI"),
        h("span", { class: "brand__shop", id: "phone-shop" }))),
    themeToggle());
}

function renderSetup() {
  const llm = (name) => meta.routes.find((r) => r.capability === "llm" && r.route === name);
  const row = (label, model) => model && h("div", { class: "setup__row" },
    h("span", { class: "eyebrow" }, label), h("span", { class: "setup__model", title: model.model }, model.model));
  document.getElementById("shop-name").textContent = meta.merchant.name;
  document.getElementById("phone-shop").textContent = meta.merchant.name;
  clear(document.getElementById("rail-foot"),
    h("a", { class: "setup", href: "#/models", style: "text-decoration:none" },
      row("Answers", llm("default")), row("Picks tools", llm("router"))),
    h("div", { class: "rail__links" },
      h("a", { class: "btn btn--ghost", href: "/docs", target: "_blank", rel: "noopener" }, "API"),
      h("a", { class: "btn btn--ghost", href: REPO, target: "_blank", rel: "noopener" }, "GitHub"),
      themeToggle()));
}

async function boot() {
  clear(view, h("div", { class: "page" }, h("div", { class: "page__inner" }, skeleton(6, 22))));
  try {
    meta = await loadMeta();
  } catch (error) {
    clear(view, h("div", { class: "page" }, h("div", { class: "page__inner" }, errorCard(error.message, boot))));
    return;
  }
  renderSetup();
  route();
}

renderChrome();
addEventListener("hashchange", () => meta && route());
boot();
