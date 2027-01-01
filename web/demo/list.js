// The list of clauses: a sign, a title and one short line for each, and the details when it opens.
//
// result.js shows it next to the visitor's agreement and checks.js for our own test agreements. Only
// those have `expected`, the label of our answer key.
import { h, source } from "./dom.js";
import { says, short, title } from "./plain.js";
import { labelWord } from "./words.js";

// Each sign has its own shape, because some people cannot see the difference between the colours.
const SIGNS = {
  differs: "M6.2 6.2l7.6 7.6M13.8 6.2l-7.6 7.6",
  missing: "M6 10h8",
  "not sure": "M7.6 7.9a2.5 2.5 0 1 1 3.5 2.3c-.8.4-1.1.8-1.1 1.6M10 14.3v.1",
  matches: "M5.8 10.4l2.9 2.9 5.6-6.2",
};
const GROUPS = [
  { labels: ["differs", "missing"], name: "Different from the rules", other: "Different or not found" },
  { labels: ["not sure"], name: "Read yourself" },
  { labels: ["matches"], name: "Match the rules" },
];

function drawing(className, path, circle) {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  const add = (name, values) => {
    const part = document.createElementNS(svg.namespaceURI, name);
    for (const [key, value] of Object.entries(values)) part.setAttribute(key, value);
    svg.append(part);
  };
  for (const [key, value] of [["viewBox", "0 0 20 20"], ["class", className], ["aria-hidden", "true"]]) svg.setAttribute(key, value);
  if (circle) add("circle", { cx: 10, cy: 10, r: 9.25 });
  add("path", { d: path });
  return svg;
}

export const sign = (label) => drawing(`sign ${label.replace(" ", "-")}`, SIGNS[label], true);
export const strong = (text) => text.split("|").map((part, n) => (n % 2 ? h("b", {}, part) : part));

// The clauses in the order of the page: what to ask first, in the order of the agreement.
export const groups = (rows) =>
  GROUPS.map((group) => ({
    name: rows.some((row) => row.label === "missing") ? (group.other ?? group.name) : group.name,
    rows: rows
      .filter((row) => group.labels.includes(row.label))
      .sort((a, b) => (a.label === "missing") - (b.label === "missing") || a.page - b.page),
  })).filter((group) => group.rows.length);

// The words of the agreement, for a small screen and for the page without the PDF.
function words(row, mark) {
  const text = row.quote ?? "";
  const at = mark.words ? text.indexOf(mark.words) : -1;
  const from = at > 150 ? text.indexOf(" ", at - 110) + 1 : 0;
  const cut = text.length > from + 340 ? text.lastIndexOf(" ", from + 340) : text.length;
  const end = at < 0 ? cut : Math.max(cut, at + mark.words.length);
  const parts = at < 0 ? [text.slice(from, end)] : [text.slice(from, at), h("mark", {}, mark.words), text.slice(at + mark.words.length, end)];
  return h("dd", { className: "words" }, h("blockquote", {}, from ? "… " : "", parts, end < text.length ? " …" : ""));
}

function details(row, mark, buttons) {
  const miss = row.expected && row.expected !== row.label;
  const quoted = row.quote && row.label !== "missing";
  const rule = h("p", { className: "law" }, `“${/^[a-z]/.test(row.rule_quote) ? "… " : ""}${row.rule_quote}”`);
  return h(
    "div",
    { className: "more" },
    h(
      "div",
      {},
      miss ? h("p", { className: "miss" }, `This result is wrong. Our answer key says: ${labelWord(row.expected)}.`) : null,
      h(
        "dl",
        {},
        h("dt", {}, "Your agreement"),
        h("dd", { className: "says" }, strong(says(row, mark))),
        quoted ? words(row, mark) : null,
        h("dt", {}, "The rule"),
        h("dd", {}, `${row.rule}.`),
      ),
      rule,
      h("div", { className: "foot" }, source(row.doc_title, row.doc_link, row.rule_page), buttons),
    ),
  );
}

// `press` is called when the visitor presses the title. `buttons` go to the end of the details.
export function item(row, mark = {}, press, buttons = []) {
  const line = short(row, mark);
  const button = h(
    "button",
    { type: "button", onclick: press },
    sign(row.label),
    h("span", { className: "title" }, h("span", { className: "unseen" }, `${labelWord(row.label)}: `), title(row), line && h("small", {}, strong(line))),
    h("i", {}, row.label === "missing" || !row.page ? "" : `Page ${row.page}`),
    drawing("arrow", "M5 7.5l5 5 5-5"),
  );
  button.setAttribute("aria-expanded", "false");
  return h("li", { className: "item" }, h("h3", {}, button), details(row, mark, buttons));
}

export function open(element, yes) {
  element.classList.toggle("on", yes);
  element.querySelector("button").setAttribute("aria-expanded", yes);
}

export const section = (name, items) =>
  h("section", { className: "group" }, h("h2", {}, name, h("span", {}, String(items.length))), h("ul", { className: "list" }, items));
