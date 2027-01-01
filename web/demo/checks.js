// Our own test agreements on the page how-good.html: a button for each, and its eight clauses.
//
// recorded.js calls agreements(). The results are recorded, and a wrong one says so.
import { h } from "./dom.js";
import { groups, item, open, section } from "./list.js";
import { BESIDE } from "./words.js";

const TITLES = ["One clause changed", "One clause missing", "Other words, hard to read"];

const summary = ({ right }) =>
  h("p", {}, `${right.replace("/", " of ")} results are the same as our answer key. `, BESIDE);

function clauses({ rows, marks }) {
  const line = (row) => {
    const element = item(row, marks[row.clause], () => open(element, !element.classList.contains("on")));
    return element;
  };
  return groups(rows.map((row) => ({ ...row, page: row.page && Number(row.page) }))).map((group) =>
    section(group.name, group.rows.map(line)),
  );
}

export function agreements(list) {
  const place = h("div");
  const tabs = list.map((agreement, n) =>
    h("button", { type: "button", onclick: () => choose(n) }, TITLES[n] ?? agreement.name, h("small", {}, `File ${agreement.name}`)),
  );
  function choose(n) {
    tabs.forEach((tab, m) => tab.setAttribute("aria-pressed", m === n));
    place.replaceChildren(summary(list[n]), ...clauses(list[n]));
  }
  choose(0);
  return [h("div", { className: "tabs", role: "group", ariaLabel: "Choose an agreement" }, tabs), place];
}
