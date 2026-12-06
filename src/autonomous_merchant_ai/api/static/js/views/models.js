// Models: which provider and model serve each route, and what each route has used so far.

import { loadUsage } from "../api.js";
import { clear, emptyState, errorCard, fmtCost, fmtInt, h, icon, skeleton } from "../dom.js";

const JOBS = {
  "llm.default": "Writes the answers and calls the tools.",
  "llm.router": "Picks which tools the main model sees for each message.",
  "embeddings.default": "Turns text into vectors. Wired into the provider layer; no tool uses it yet.",
  "vision.default": "Reads images. Wired into the provider layer; no tool uses it yet.",
};
const PRESETS = [
  ["configs/openai.yaml", "OpenAI on every route: a strong model answers, a cheap one picks the tools."],
  ["configs/self-hosted.yaml", "Your own model behind any OpenAI-compatible server: Ollama, vLLM, LM Studio, TGI, llama.cpp."],
  ["configs/hybrid.yaml", "A local model picks the tools, a hosted model writes the answers."],
];

export function mount(view, _params, meta) {
  const stats = h("div");
  const routes = h("div", { class: "grid grid--3" });
  const refresh = h("button", { class: "btn btn--secondary btn--sm", type: "button", onclick: load }, icon("refresh", 16), "Refresh");

  clear(view, h("div", { class: "page" }, h("div", { class: "page__inner" },
    h("header", { class: "page__head" },
      h("div", null,
        h("h1", { class: "page__title" }, "Models"),
        h("p", { class: "page__lede" },
          "Every job has its own route. Swap the vendor or the model in one YAML file, hosted or self-hosted, ",
          "and the agent never changes.")),
      refresh),
    stats,
    h("section", { class: "section" },
      h("div", { class: "section__head" }, h("h2", { class: "section__title" }, "Routes")),
      routes),
    h("section", { class: "section" },
      h("div", { class: "section__head" }, h("h2", { class: "section__title" }, "Providers")),
      h("div", { class: "grid grid--2" }, meta.providers.map((provider) => providerCard(provider, meta)))),
    h("section", { class: "section" },
      h("div", { class: "section__head" }, h("h2", { class: "section__title" }, "Swap it in one file")),
      h("div", { class: "swap" },
        h("div", { class: "card" },
          h("p", { class: "eyebrow", style: "margin-bottom:10px" }, "This server, as YAML"),
          yamlBlock(meta)),
        h("div", { class: "presets" },
          PRESETS.map(([file, text]) => h("div", { class: "card preset" },
            h("div", { class: "preset__file" }, file), h("p", { class: "preset__text" }, text))),
          h("pre", { class: "code" }, h("span", { class: "c" }, "# pick one at start-up\n"), "AMAI_CONFIG=configs/hybrid.yaml")))))));

  async function load() {
    refresh.disabled = true;
    if (!stats.firstChild) {
      clear(stats, h("div", { class: "card" }, skeleton(2, 24)));
      clear(routes, meta.routes.map(() => h("div", { class: "card" }, skeleton(5, 18))));
    }
    try {
      const usage = await loadUsage();
      clear(stats, statStrip(usage, meta.providers.some((provider) => provider.type === "demo")));
      clear(routes, meta.routes.map((route) => routeCard(route, usage)));
    } catch (error) {
      clear(stats, errorCard(error.message, load));
      clear(routes, meta.routes.map((route) => routeCard(route, {})));
    } finally {
      refresh.disabled = false;
    }
  }
  load();
}

function statStrip(usage, offline) {
  const all = Object.values(usage);
  if (all.length === 0) {
    return h("div", { class: "card" }, emptyState({
      glyph: "models",
      title: "No model calls yet",
      text: "Ask something first. Requests, tokens and estimated cost show up here per route.",
      action: h("a", { class: "btn btn--secondary", href: "#/ask" }, "Go to Ask", icon("arrow", 16)),
    }));
  }
  const sum = (key) => all.reduce((total, route) => total + route[key], 0);
  const stat = (label, value, accent) => h("div", null,
    h("div", { class: "eyebrow" }, label), h("div", { class: `stat__value${accent ? " stat__value--accent" : ""}` }, value));
  return h("div", null,
    h("div", { class: "statstrip" },
      stat("Model calls", fmtInt(sum("requests"))),
      stat("Tokens in", fmtInt(sum("input_tokens"))),
      stat("Tokens out", fmtInt(sum("output_tokens"))),
      stat("Estimated cost", fmtCost(sum("cost_usd")), true)),
    offline && h("p", { class: "note" },
      "Offline demo model: it counts tokens with a simple estimate, and its prices are sample values from the config file."));
}

function routeCard(route, usage) {
  const key = `${route.capability}.${route.route}`;
  const used = usage[key];
  const totalTokens = Object.values(usage).reduce((total, r) => total + r.input_tokens + r.output_tokens, 0);
  const tokens = used ? used.input_tokens + used.output_tokens : 0;
  const priced = route.pricing.input_per_1m > 0 || route.pricing.output_per_1m > 0;
  const figure = (label, value) => h("div", null, h("div", { class: "eyebrow" }, label), h("div", { class: "route__figure" }, value));
  return h("article", { class: "card route" },
    h("div", { class: "route__top" },
      h("span", { class: "route__name" }, key),
      h("span", { class: "pill pill--info" }, route.capability)),
    h("div", null,
      h("h3", { class: "route__model" }, route.model),
      h("p", { class: "route__job" }, JOBS[key] ?? "A custom route.")),
    h("div", { class: "route__meta" },
      h("span", { class: "chip chip--mono" }, `provider: ${route.provider}`),
      h("span", { class: "chip" }, priced
        ? `$${route.pricing.input_per_1m.toFixed(2)} in / $${route.pricing.output_per_1m.toFixed(2)} out per 1M`
        : "No pricing set")),
    h("div", { class: "route__usage" },
      figure("Calls", used ? fmtInt(used.requests) : "0"),
      figure("Tokens", fmtInt(tokens)),
      figure("Cost", used ? fmtCost(used.cost_usd) : "$0.00")),
    h("div", { class: "share", title: "Share of all tokens" },
      h("i", { style: `width:${totalTokens ? (tokens / totalTokens) * 100 : 0}%` })));
}

function providerCard(provider, meta) {
  const serves = meta.routes.filter((route) => route.provider === provider.name);
  return h("article", { class: "card provider" },
    h("div", { class: "provider__top" },
      h("h3", { class: "provider__name" }, provider.name),
      h("span", { class: "pill" }, provider.type)),
    h("dl", { class: "provider__facts" },
      h("dt", null, "Endpoint"),
      h("dd", null, provider.base_url ?? (["demo", "fake"].includes(provider.type) ? "in-process, no network" : "vendor default")),
      h("dt", null, "Can do"),
      h("dd", null, provider.capabilities.map((c) => h("span", { class: "pill pill--info" }, c))),
      h("dt", null, "Serves"),
      h("dd", null, serves.length > 0
        ? serves.map((route) => h("span", { class: "chip chip--mono" }, `${route.capability}.${route.route}`))
        : "no route")));
}

function yamlBlock(meta) {
  const pre = h("pre", { class: "code" });
  const line = (indent, key, value) => pre.append("  ".repeat(indent), h("span", { class: "k" }, `${key}:`), value ? ` ${value}` : "", "\n");
  line(0, "providers");
  for (const provider of meta.providers) {
    line(1, provider.name);
    line(2, "type", provider.type);
    if (provider.base_url) line(2, "base_url", provider.base_url);
  }
  line(0, "models");
  for (const capability of [...new Set(meta.routes.map((route) => route.capability))]) {
    line(1, capability);
    for (const route of meta.routes.filter((r) => r.capability === capability)) {
      line(2, route.route, `{ provider: ${route.provider}, model: ${route.model} }`);
    }
  }
  return pre;
}
