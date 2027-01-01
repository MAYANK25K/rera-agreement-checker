// The result of one agreement: the eight clauses, which open one by one.
//
// main.js shows it for the visitor's PDF and checks.js for our own test agreements. Only those
// have `expected`, the label of our answer key.
import { badge, h, source, withMarks } from "./dom.js";
import { headline, problemsFirst } from "./say.js";
import { BESIDE, LABELS, NOT_FOUND, WARNING, clauseName, labelWord, unreadText } from "./words.js";

const MISS = { "not sure": "The tool was too careful here." };

const paper = (title, ...inside) =>
  h("section", { className: "paper" }, h("h3", {}, title), ...inside);

const agreementText = (row) =>
  paper(
    row.page ? `Your agreement, page ${row.page}` : "Your agreement",
    row.quote ? h("blockquote", {}, withMarks(row.quote)) : h("p", {}, NOT_FOUND),
  );

const ruleText = (row) =>
  paper(
    `The rule: ${row.rule.toLowerCase()}`,
    h("blockquote", {}, withMarks(row.rule_quote)),
    source(row.doc_title, row.doc_link, row.rule_page),
  );

function miss(row) {
  if (!row.expected || row.expected === row.label) return null;
  const text = `${MISS[row.label] ?? "This result is wrong."} Our answer key says: ${labelWord(row.expected)}.`;
  return h("p", { className: "miss" }, text);
}

const clause = (row, n) =>
  h(
    "details",
    { className: row.label.replace(" ", "-"), open: n === 0 && row.label !== "matches" },
    h(
      "summary",
      {},
      h("span", {}, clauseName(row.clause), h("small", {}, row.reason)),
      badge(row.label, labelWord(row.label)),
    ),
    miss(row),
    h("div", { className: "both" }, agreementText(row), ruleText(row)),
    h("p", { className: "means" }, LABELS[row.label]?.means),
  );

export const clauses = (rows) => h("div", { className: "clauses" }, problemsFirst(rows).map(clause));

// The heading takes the focus, so a screen reader starts with the result.
export function result({ rows, name, unread }, ...buttons) {
  return [
    h("h2", { id: "result-title", tabIndex: -1 }, headline(rows)),
    h("p", { className: "file" }, name),
    unread.length ? h("p", { className: "miss" }, unreadText(unread)) : null,
    h("p", {}, "Open a clause to see the words of your agreement next to the rule."),
    clauses(rows),
    h("p", { className: "means" }, BESIDE),
    h("p", { className: "warning" }, WARNING),
    h("div", { className: "buttons" }, buttons),
  ].filter(Boolean);
}
