// A small, safe Markdown subset for model answers: paragraphs, bold, inline code, bullet
// lists, quotes and tables. It builds DOM nodes directly, so nothing in an answer is parsed
// as HTML.

import { h } from "./dom.js";

const INLINE = /(\*\*[^*]+\*\*|`[^`]+`)/g;

function inline(text) {
  return text.split(INLINE).filter(Boolean).map((part) => {
    if (part.startsWith("**") && part.length > 4) return h("strong", null, part.slice(2, -2));
    if (part.startsWith("`") && part.length > 2) return h("code", null, part.slice(1, -1));
    return part;
  });
}

const cells = (line) => line.trim().replace(/^\||\|$/g, "").split("|").map((cell) => cell.trim());
const isRule = (line) => /^\s*\|?[\s:|-]+\|?\s*$/.test(line) && line.includes("-");

function table(lines) {
  const [head, ...body] = lines.filter((line) => !isRule(line));
  return h("div", { class: "table-wrap" },
    h("table", null,
      h("thead", null, h("tr", null, cells(head).map((cell) => h("th", null, cell)))),
      h("tbody", null, body.map((line) => h("tr", null, cells(line).map((cell) => h("td", null, inline(cell))))))));
}

export function renderMarkdown(source) {
  const root = h("div", { class: "md" });
  const lines = source.replace(/\r/g, "").split("\n");
  let i = 0;
  const take = (test) => {
    const taken = [];
    while (i < lines.length && test(lines[i])) taken.push(lines[i++]);
    return taken;
  };
  while (i < lines.length) {
    const line = lines[i];
    if (!line.trim()) i++;
    else if (line.trimStart().startsWith("|")) root.append(table(take((l) => l.trimStart().startsWith("|"))));
    else if (/^\s*[-*] /.test(line)) {
      root.append(h("ul", null, take((l) => /^\s*[-*] /.test(l)).map((l) => h("li", null, inline(l.replace(/^\s*[-*] /, ""))))));
    } else if (line.startsWith(">")) {
      root.append(h("blockquote", null, inline(take((l) => l.startsWith(">")).map((l) => l.replace(/^>\s?/, "")).join(" "))));
    } else {
      const text = take((l) => l.trim() && !/^\s*([-*] |\||>)/.test(l)).join(" ");
      root.append(h("p", null, inline(text)));
    }
  }
  return root;
}
