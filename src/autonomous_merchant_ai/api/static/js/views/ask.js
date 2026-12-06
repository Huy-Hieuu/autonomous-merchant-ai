// Ask: the conversation, with a receipt for every tool call and a trace of how the turn ran.

import { ApiError, parseToolContent, streamChat } from "../api.js";
import { clear, errorCard, fmtInt, fmtSeconds, h, icon } from "../dom.js";
import { renderMarkdown } from "../markdown.js";
import { receipt } from "../receipts.js";

const SUGGESTIONS = [
  ["Sales", "How were sales in the last 7 days? And my top 3 products?"],
  ["Stock", "Which products are low on stock?"],
  ["Orders", "Where is order O0042?"],
  ["Catalog", "Set the price of Ceramic Mug to 13.50"],
  ["Customers", "Draft a message to Riley Chen about her latest order"],
  ["Orders", "Show me pending orders"],
];

// The conversation outlives the view, so switching to Shop and back keeps it (and a turn
// that is still streaming keeps updating its own elements while the view is away).
const state = { conversationId: null, turns: [], selected: null, running: null, draft: "" };
let ui = null;

/** Put text in the composer the next time Ask opens. */
export function prefill(text) {
  state.draft = text;
}

export function mount(view, _params, meta) {
  const route = (name) => meta.routes.find((r) => r.capability === "llm" && r.route === name);
  const models = { main: route("default").model, router: route("router")?.model };

  const input = h("textarea", {
    rows: "1", name: "message",
    placeholder: matchMedia("(max-width: 719px)").matches ? "Ask about your shop" : "Ask about sales, orders, products or customers", "aria-label": "Message",
    oninput: () => { state.draft = input.value; syncComposer(); },
    onkeydown: (event) => {
      if (event.key === "Enter" && !event.shiftKey && !event.isComposing) { event.preventDefault(); submit(); }
    },
  });
  const send = h("button", { class: "send", type: "submit" });
  const fresh = h("button", { class: "btn btn--secondary btn--sm", type: "button", onclick: reset }, icon("plus", 16), "New conversation");
  const scroll = h("div", { class: "ask__scroll" });
  const inspector = h("aside", { class: "inspector", "aria-label": "Run trace" });
  const backdrop = h("div", { class: "backdrop", onclick: () => toggleInspector(false) });

  clear(view, h("div", { class: "ask" },
    h("div", { class: "ask__col" },
      h("header", { class: "ask__bar" },
        h("h1", { class: "ask__bar-title" }, meta.merchant.name),
        meta.demo_data && h("span", { class: "chip" }, h("span", { class: "dot", style: "color:var(--positive)" }), "Demo data"),
        h("div", { class: "ask__bar-actions" }, fresh)),
      scroll,
      h("div", { class: "composer-wrap" },
        h("form", { class: "composer", onsubmit: (event) => { event.preventDefault(); submit(); } }, input, send),
        h("p", { class: "composer__note" },
          h("span", null, "Answers by ", h("b", null, models.main)),
          models.router && h("span", null, "Tools picked by ", h("b", null, models.router)),
          h("span", null, "Enter to send")))),
    inspector, backdrop));

  function submit() {
    if (state.running) return state.running.abort();
    const question = input.value.trim();
    if (!question) return;
    input.value = state.draft = "";
    ask(question);
  }

  function reset() {
    state.running?.abort();
    Object.assign(state, { conversationId: null, turns: [], selected: null });
    renderThread();
    renderInspector();
    syncComposer();
    input.focus();
  }

  function syncComposer() {
    const running = Boolean(state.running);
    send.className = `send${running ? " send--stop" : ""}`;
    send.disabled = !running && !input.value.trim();
    send.setAttribute("aria-label", running ? "Stop" : "Send");
    clear(send, icon(running ? "stop" : "up", 20));
    fresh.disabled = state.turns.length === 0;
  }

  function renderThread() {
    if (state.turns.length > 0) {
      clear(scroll, h("div", { class: "thread" }, state.turns.map((turn) => turn.el)));
      scroll.scrollTop = scroll.scrollHeight;
      return;
    }
    clear(scroll, h("div", { class: "hero" },
      h("p", { class: "eyebrow" }, `${meta.merchant.name} · ${meta.tools.length} tools ready`),
      h("h2", { class: "hero__title" }, "Ask your shop.", h("br"), "Get answers with ", h("em", null, "receipts"), "."),
      h("p", { class: "hero__lede" },
        "The assistant plans the work, runs tools on your shop data and answers with real numbers. ",
        "Every figure comes with the tool call that produced it."),
      h("div", { class: "suggestions" }, SUGGESTIONS.map(([label, text]) =>
        h("button", { class: "suggestion", type: "button", onclick: () => ask(text) },
          h("span", { class: "eyebrow" }, label),
          h("span", { class: "suggestion__text" }, text),
          icon("arrow", 18))))));
  }

  function renderInspector() {
    const close = h("button", { class: "btn btn--ghost btn--icon inspector__close", type: "button", "aria-label": "Close trace", onclick: () => toggleInspector(false) }, icon("close", 18));
    const turn = state.selected;
    if (!turn) {
      clear(inspector,
        h("div", { class: "inspector__head" }, h("span", { class: "eyebrow" }, "How a turn runs"), close),
        h("ol", { class: "howto" },
          models.router && h("li", null, h("div", null, h("strong", null, "A small model picks the tools"),
            h("span", null, h("b", null, models.router), ` narrows ${meta.tools.length} tools to the few this message needs.`))),
          h("li", null, h("div", null, h("strong", null, "The main model plans"),
            h("span", null, h("b", null, models.main), ` decides which tools to call, in up to ${meta.max_steps} steps.`))),
          h("li", null, h("div", null, h("strong", null, "Tools run on your data"),
            h("span", null, "Arguments are validated. Errors go back to the model so it can correct itself."))),
          h("li", null, h("div", null, h("strong", null, "The answer streams back"),
            h("span", null, "With a receipt for every number, and nothing is sent to customers on its own.")))),
        h("div", null,
          h("p", { class: "eyebrow", style: "margin-bottom:8px" }, "Tools"),
          h("div", { class: "trace__chips" }, meta.tools.map((tool) =>
            h("a", { class: "chip chip--mono chip--outline", href: `#/tools/${tool.name}`, style: "text-decoration:none" }, tool.name)))));
      return;
    }
    const tokens = turn.usage ? turn.usage.input_tokens + turn.usage.output_tokens : null;
    const status = { running: ["chip--accent", "Running"], done: ["", "Done"], error: ["chip--accent", "Failed"], stopped: ["", "Stopped"] }[turn.status];
    clear(inspector,
      h("div", { class: "inspector__head" },
        h("span", { class: "eyebrow" }, "Run trace"),
        h("span", { style: "display:flex;align-items:center;gap:6px" }, h("span", { class: `chip ${status[0]}` }, status[1]), close)),
      h("p", { class: "inspector__question" }, turn.question),
      h("ol", { class: "trace" }, traceRows(turn, models, meta.tools.length)),
      h("div", { class: "totals" },
        total("Steps", turn.steps ?? Math.max(1, ...turn.calls.map((call) => call.step))),
        total("Tools", turn.calls.length),
        total("Tokens", tokens == null ? "-" : fmtInt(tokens))),
      h("dl", { class: "facts" },
        fact("Tokens in", turn.usage ? fmtInt(turn.usage.input_tokens) : "-"),
        fact("Tokens out", turn.usage ? fmtInt(turn.usage.output_tokens) : "-"),
        fact("Time", turn.durationMs == null ? "-" : fmtSeconds(turn.durationMs)),
        fact("Request id", turn.requestId ?? "-"),
        fact("Conversation", state.conversationId ?? "new")));
  }

  function toggleInspector(open) {
    inspector.classList.toggle("inspector--open", open);
    backdrop.classList.toggle("backdrop--open", open);
  }

  ui = { meta, renderThread, renderInspector, syncComposer, toggleInspector, scroll };
  input.value = state.draft;
  renderThread();
  renderInspector();
  syncComposer();
  if (matchMedia("(pointer: fine)").matches) input.focus();
  return () => { ui = null; };
}

// ---------- one turn ----------

async function ask(question) {
  if (state.running) return;
  const controller = new AbortController();
  const turn = newTurn(question);
  state.turns.push(turn);
  state.selected = turn;
  state.running = controller;
  ui?.renderThread();
  refresh(turn);
  try {
    for await (const event of streamChat(question, state.conversationId, controller.signal)) {
      apply(turn, event);
      refresh(turn);
    }
    if (turn.status === "running") fail(turn, "The stream ended before the answer was complete.");
  } catch (error) {
    if (controller.signal.aborted) settle(turn, "stopped");
    else fail(turn, error instanceof ApiError ? error.message : String(error));
  } finally {
    if (state.running === controller) state.running = null;
    refresh(turn);
  }
}

function newTurn(question) {
  const body = h("div", { class: "turn__body" });
  const turn = {
    question, status: "running", startedAt: performance.now(), durationMs: null, requestId: null,
    selected: null, calls: [], steps: null, usage: null, error: null, answering: false,
    body, text: null, group: null, thinking: null,
    el: h("section", { class: "turn" }, h("div", { class: "bubble" }, question), body),
  };
  setThinking(turn, ui?.meta.routes.some((r) => r.route === "router") ? "Picking tools" : "Thinking");
  return turn;
}

function apply(turn, event) {
  switch (event.type) {
    case "request":
      turn.requestId = event.id;
      break;
    case "tools_selected":
      turn.selected = event.tools;
      setThinking(turn, "Planning");
      break;
    case "text_delta":
      appendText(turn, event.text);
      break;
    case "tool_call":
      addCall(turn, event);
      break;
    case "tool_result":
      finishCall(turn, event);
      break;
    case "done":
      state.conversationId = event.conversation_id;
      turn.steps = event.steps;
      turn.usage = event.usage;
      settle(turn, "done");
      break;
    case "error":
      fail(turn, event.message);
      break;
  }
}

function appendText(turn, text) {
  if (!turn.text) {
    if (!text.trim()) return;
    setThinking(turn, null);
    turn.text = { source: "", el: h("div", { class: "answer answer--streaming" }) };
    turn.body.append(turn.text.el);
    turn.group = null;
    turn.answering = true;
  }
  turn.text.source += text;
  clear(turn.text.el, renderMarkdown(turn.text.source));
}

function closeText(turn) {
  turn.text?.el.classList.remove("answer--streaming");
  turn.text = null;
}

function addCall(turn, event) {
  closeText(turn);
  setThinking(turn, null);
  turn.answering = false;
  if (!turn.group) {
    turn.group = h("div", { class: "receipts" });
    turn.body.append(turn.group);
  }
  let args = {};
  try { args = JSON.parse(event.arguments); } catch { args = { arguments: event.arguments }; }
  const call = { id: event.id, name: event.name, step: event.step, args, pending: true };
  call.el = receipt(call);
  turn.calls.push(call);
  turn.group.append(call.el);
}

function finishCall(turn, event) {
  const call = turn.calls.find((c) => c.id === event.id);
  if (!call) return;
  Object.assign(call, parseToolContent(event.content, event.is_error), { pending: false });
  const done = receipt(call, {
    currency: ui?.meta.merchant.currency,
    earlier: turn.calls.slice(0, turn.calls.indexOf(call)),
  });
  call.el.replaceWith(done);
  call.el = done;
  setThinking(turn, "Reading results");
}

function settle(turn, status) {
  turn.status = status;
  turn.durationMs = performance.now() - turn.startedAt;
  closeText(turn);
  setThinking(turn, null);
  for (const call of turn.calls.filter((c) => c.pending)) call.el.remove();
  turn.calls = turn.calls.filter((c) => !c.pending);
  const tokens = turn.usage && `${fmtInt(turn.usage.input_tokens)} in / ${fmtInt(turn.usage.output_tokens)} out tokens`;
  const steps = turn.steps && `${turn.steps} ${turn.steps === 1 ? "step" : "steps"}`;
  const tools = turn.calls.length > 0 && `${turn.calls.length} ${turn.calls.length === 1 ? "tool" : "tools"}`;
  const parts = [status === "stopped" && "Stopped", steps, tools, tokens, fmtSeconds(turn.durationMs)].filter(Boolean);
  turn.el.append(h("div", { class: "turn__meta" },
    h("button", { class: "btn btn--ghost", type: "button", onclick: () => showTrace(turn) }, icon("trace", 14), "Trace"),
    parts.map((part) => h("span", null, part))));
}

function fail(turn, message) {
  turn.error = message;
  settle(turn, "error");
  turn.body.append(errorCard(message, () => ask(turn.question)));
}

function setThinking(turn, label) {
  turn.thinking?.remove();
  turn.thinking = label && h("div", { class: "thinking", role: "status" },
    h("span", { class: "thinking__dots" }, h("i"), h("i"), h("i")), label);
  if (turn.thinking) turn.body.append(turn.thinking);
}

function showTrace(turn) {
  state.selected = turn;
  ui?.renderInspector();
  ui?.toggleInspector(true);
}

/** Bring the mounted view in step with a turn that changed. */
function refresh(turn) {
  if (!ui) return;
  const { scroll } = ui;
  if (scroll.scrollHeight - scroll.scrollTop - scroll.clientHeight < 240) scroll.scrollTop = scroll.scrollHeight;
  if (state.selected === turn) ui.renderInspector();
  ui.syncComposer();
}

// ---------- trace ----------

function traceRows(turn, models, toolCount) {
  const rows = [];
  if (turn.selected) {
    rows.push(traceRow("router", "Router", [h("b", null, models.router), ` offered ${turn.selected.length} of ${toolCount} tools`],
      turn.selected.map((name) => h("span", { class: "chip chip--mono chip--info" }, name))));
  }
  const steps = [...new Set(turn.calls.map((call) => call.step))];
  for (const step of steps) {
    const calls = turn.calls.filter((call) => call.step === step);
    rows.push(traceRow("step", `Step ${step}`, [h("b", null, models.main), ` asked for ${calls.length} ${calls.length === 1 ? "tool" : "tools"}`]));
    for (const call of calls) {
      const kind = call.pending ? "live" : call.error ? "error" : "tool";
      rows.push(traceRow(kind, "Tool", [h("b", null, call.name), call.pending ? " is running" : call.error ? ` failed: ${call.error}` : ` returned ${summary(call.data)}`]));
    }
  }
  const last = (steps.at(-1) ?? 0) + 1;
  if (turn.status === "error") rows.push(traceRow("error", "Error", [turn.error]));
  else if (turn.status === "stopped") rows.push(traceRow("step", "Stopped", ["You stopped this turn. Nothing was saved to memory."]));
  else if (turn.answering || turn.status === "done") {
    rows.push(traceRow(turn.status === "running" ? "live" : "step", `Step ${last}`, [h("b", null, models.main), turn.status === "running" ? " is writing the answer" : " wrote the answer"]));
  } else rows.push(traceRow("live", "Working", ["Waiting for the model"]));
  return rows;
}

function traceRow(kind, label, line, chips) {
  return h("li", { class: `trace__row trace__row--${kind}` },
    h("span", { class: "trace__dot" }),
    h("div", { class: "trace__label" }, h("span", { class: "eyebrow" }, label)),
    h("div", { class: "trace__line" }, line),
    chips?.length > 0 && h("div", { class: "trace__chips" }, chips));
}

function summary(data) {
  if (Array.isArray(data)) return `${data.length} ${data.length === 1 ? "row" : "rows"}`;
  if (data && typeof data === "object") return `${Object.keys(data).length} fields`;
  return "a value";
}

const total = (label, value) =>
  h("div", null, h("div", { class: "eyebrow" }, label), h("div", { class: "totals__value" }, String(value)));
const fact = (label, value) => [h("dt", null, label), h("dd", { title: value }, value)];
