// Tools: what the agent can do, with a form generated from each tool's JSON Schema.
// Running a tool here goes through the same validation as a call from the model.

import { runTool } from "../api.js";
import { clear, errorCard, h, icon, skeleton } from "../dom.js";
import { jsonBlock, receipt } from "../receipts.js";

const PLACEHOLDERS = { product_id: "P005", customer_id: "C005", order_id: "O0042", query: "mug", message: "Hi Riley, your order is ready." };

export function mount(view, [selected], meta) {
  const tool = meta.tools.find((t) => t.name === selected) ?? meta.tools[0];
  clear(view, h("div", { class: "page" }, h("div", { class: "page__inner" },
    h("header", { class: "page__head" },
      h("div", null,
        h("h1", { class: "page__title" }, "Tools"),
        h("p", { class: "page__lede" },
          `The ${meta.tools.length} things the assistant can do. Each one is a single file with typed parameters, `,
          "so the schema the model sees and the validation of what it sends come from one source."))),
    h("div", { class: "tools" },
      h("nav", { class: "toollist", "aria-label": "Tools" }, meta.tools.map((t) =>
        h("a", { class: "tool", href: `#/tools/${t.name}`, "aria-current": t === tool && "true" },
          h("div", { class: "tool__name" }, t.name),
          h("p", { class: "tool__desc" }, t.description)))),
      detail(tool, meta)))));
}

function detail(tool, meta) {
  const fields = schemaFields(tool.parameters);
  const result = h("div", { class: "result-slot" },
    h("p", { class: "muted" }, "Run the tool to see its receipt. Bad arguments come back as an error result, exactly as the model would see them."));
  const run = h("button", { class: "btn btn--primary", type: "submit" }, icon("play", 16), "Run tool");

  async function submit(event) {
    event.preventDefault();
    const args = {};
    for (const field of fields) {
      const raw = field.input.value.trim();
      if (raw === "") continue;
      args[field.name] = field.numeric ? Number(raw) : raw;
    }
    run.disabled = true;
    clear(result, h("div", { class: "card" }, skeleton(4, 18)));
    try {
      const { data, error } = await runTool(tool.name, args);
      clear(result, receipt({ name: tool.name, args, data, error }, { currency: meta.merchant.currency }));
    } catch (error) {
      clear(result, errorCard(error.message, () => form.requestSubmit()));
    } finally {
      run.disabled = false;
    }
  }

  const form = h("form", { class: "form", onsubmit: submit, novalidate: true },
    fields.map((field) => h("label", { class: `field${field.wide ? " field--wide" : ""}` },
      h("span", { class: "field__label" }, field.name,
        h("span", { class: "field__type" }, field.type),
        field.required && h("span", { class: "field__req" }, "required")),
      field.input,
      field.description && h("span", { class: "field__help" }, field.description))),
    h("div", { class: "form__actions" }, run,
      h("span", { class: "chip chip--mono chip--outline" }, `POST /v1/tools/${tool.name}`)));

  return h("div", { class: "tooldetail" },
    h("div", { class: "card", style: "display:flex;flex-direction:column;gap:18px" },
      h("div", null,
        h("h2", { class: "tooldetail__name" }, tool.name),
        h("p", { class: "muted", style: "margin-top:6px;max-width:64ch" }, tool.description)),
      form,
      h("details", { class: "receipt__raw", style: "margin-top:0" },
        h("summary", null, icon("chevron", 12), "JSON Schema the model sees"),
        jsonBlock(tool.parameters))),
    result);
}

/** Flatten a pydantic JSON Schema into form fields. */
function schemaFields(schema) {
  const required = new Set(schema.required ?? []);
  const today = new Date();
  const isoDay = (offset) => new Date(today.getTime() - offset * 864e5).toISOString().slice(0, 10);
  return Object.entries(schema.properties ?? {}).map(([name, property]) => {
    let spec = property;
    const options = spec.anyOf ?? spec.allOf;
    if (options) spec = { ...spec, ...options.find((option) => option.type !== "null") };
    if (spec.$ref) spec = { ...spec, ...schema.$defs[spec.$ref.split("/").pop()] };
    const numeric = spec.type === "integer" || spec.type === "number";
    const type = spec.enum ? "choice" : spec.format === "date" ? "date" : spec.type;
    const base = { class: "input", name, placeholder: PLACEHOLDERS[name] ? `e.g. ${PLACEHOLDERS[name]}` : "" };
    let input;
    if (spec.enum) {
      input = h("select", base,
        !required.has(name) && property.default == null && h("option", { value: "" }, "any"),
        spec.enum.map((value) => h("option", { value, selected: value === property.default }, value)));
    } else if (name === "message") {
      input = h("textarea", { ...base, rows: "3" });
    } else {
      input = h("input", {
        ...base,
        type: numeric ? "number" : type === "date" ? "date" : "text",
        step: spec.type === "number" ? "0.01" : null,
        min: spec.minimum,
        max: spec.maximum,
        value: property.default ?? (type === "date" ? isoDay(name.startsWith("start") ? 6 : 0) : ""),
      });
    }
    return {
      name, type, numeric, input,
      required: required.has(name),
      wide: name === "message",
      description: property.description,
    };
  });
}
