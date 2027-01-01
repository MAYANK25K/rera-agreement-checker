// The agreements: a button for each, its eight clauses, and the two texts of the chosen clause.
//
// main.js calls example() for the top of the page and agreements() for the list. The opened
// clause stands right after its button, so a screen reader and a phone show it in order.
import { badge, h, source, withMarks } from "./dom.js";
import { BESIDE, LABELS, NOT_FOUND, clauseName, labelWord } from "./words.js";

const TITLES = ["One clause changed", "One clause missing", "Other words, hard to read"];

const MISS = { "not sure": "The tool was too careful here." };

const paper = (title, ...inside) =>
  h("section", { className: "paper" }, h("h4", {}, title), ...inside);

const agreementText = (row) =>
  paper(
    row.page ? `The agreement, page ${row.page}` : "The agreement",
    row.quote ? h("blockquote", {}, withMarks(row.quote)) : h("p", {}, NOT_FOUND),
  );

const ruleText = (row) =>
  paper(
    `The rule: ${row.rule.toLowerCase()}`,
    h("blockquote", {}, withMarks(row.rule_quote)),
    source(row.doc_title, row.doc_link, row.rule_page),
  );

// The first changed clause of the recorded checks, as a lawyer would mark it on paper.
export function example(list) {
  const row = list.flatMap((a) => a.rows).find((r) => r.label === "differs");
  return h(
    "figure",
    { className: "sheet" },
    h("blockquote", {}, withMarks(row.quote)),
    h("figcaption", {}, badge(row.label, labelWord(row.label)), h("span", {}, row.reason)),
  );
}

function detail(row) {
  const other = row.label !== row.expected;
  return h(
    "div",
    { className: `detail ${row.label.replace(" ", "-")}` },
    h("h3", {}, clauseName(row.clause)),
    h("p", { className: "verdict" }, badge(row.label, labelWord(row.label)), h("span", {}, row.reason)),
    other ? h("p", { className: "miss" }, `${MISS[row.label] ?? "This result is wrong."} Our answer key says: ${labelWord(row.expected)}.`) : null,
    h("div", { className: "both" }, agreementText(row), ruleText(row)),
    h("p", { className: "means" }, LABELS[row.label].means),
  );
}

function clauses(rows) {
  const box = h("div", { className: "clauses" });
  const buttons = rows.map((row) =>
    h(
      "button",
      { type: "button", onclick: () => open(row) },
      h("span", {}, clauseName(row.clause)),
      badge(row.label, labelWord(row.label)),
    ),
  );
  let shown = null;
  function open(row) {
    const button = buttons[rows.indexOf(row)];
    for (const each of buttons) each.setAttribute("aria-expanded", each === button);
    shown?.remove();
    button.after((shown = detail(row)));
  }
  box.append(...buttons);
  open(rows.find((row) => row.label !== "matches") ?? rows[0]);
  return box;
}

const summary = ({ right, rows }) =>
  h(
    "p",
    { className: "summary" },
    Object.keys(LABELS).map((label) => {
      const count = rows.filter((row) => row.label === label).length;
      return count ? h("span", {}, badge(label, `${count} ${labelWord(label).toLowerCase()}`)) : null;
    }),
    h("span", {}, `${right.replace("/", " of ")} results are the same as our answer key.`),
  );

export function agreements(list) {
  const place = h("div");
  const tabs = list.map((agreement, n) =>
    h("button", { type: "button", onclick: () => choose(n) }, TITLES[n] ?? agreement.name, h("small", {}, `File ${agreement.name}`)),
  );
  function choose(n) {
    tabs.forEach((tab, m) => tab.setAttribute("aria-pressed", m === n));
    place.replaceChildren(summary(list[n]), h("p", { className: "means" }, BESIDE), clauses(list[n].rows));
  }
  choose(0);
  return [h("div", { className: "tabs", role: "group", ariaLabel: "Choose an agreement" }, tabs), place];
}
