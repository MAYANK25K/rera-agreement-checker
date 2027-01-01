// Our own test agreements on the page how-good.html: a button for each, and its eight clauses.
//
// recorded.js calls agreements(). The results are recorded, and a wrong one says so.
import { h } from "./dom.js";
import { clauses } from "./results.js";
import { BESIDE } from "./words.js";

const TITLES = ["One clause changed", "One clause missing", "Other words, hard to read"];

const summary = ({ right }) =>
  h("p", {}, `${right.replace("/", " of ")} results are the same as our answer key. `, BESIDE);

export function agreements(list) {
  const place = h("div");
  const tabs = list.map((agreement, n) =>
    h("button", { type: "button", onclick: () => choose(n) }, TITLES[n] ?? agreement.name, h("small", {}, `File ${agreement.name}`)),
  );
  function choose(n) {
    tabs.forEach((tab, m) => tab.setAttribute("aria-pressed", m === n));
    place.replaceChildren(summary(list[n]), clauses(list[n].rows));
  }
  choose(0);
  return [h("div", { className: "tabs", role: "group", ariaLabel: "Choose an agreement" }, tabs), place];
}
