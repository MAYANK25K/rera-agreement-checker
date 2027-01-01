// The result of one PDF: the list on the left works together with the agreement on the right.
//
// main.js calls showResult(). A press on a title opens the clause and shows its place in the
// agreement, and a second press closes it again.
import { calm, clear, goToPage, point, showPages } from "./desk.js";
import { h } from "./dom.js";
import { groups, item, open, section } from "./list.js";
import { write } from "./mail.js";
import { heading, title } from "./plain.js";
import { BESIDE, unreadText } from "./words.js";

const at = (id) => document.getElementById(id);
let rows = [];
let marks = {};
let items = [];
let opened = -1; // the place of the open clause in the list, or -1

function choose(n, jump = false) {
  opened = n;
  items.forEach((element, m) => open(element, m === n));
  if (n < 0) return clear();
  point(rows[n], marks[rows[n].clause], jump);
  if (!jump) items[n].scrollIntoView({ block: "nearest" });
}

function next(n) {
  choose(n + 1);
  items[n + 1].querySelector("button").focus({ preventScroll: true });
}

// On a small screen the agreement has no room beside the list, so it opens over it.
function see(n) {
  document.body.classList.add("see");
  at("back").focus();
  choose(n, true);
}

function buttons(row, n) {
  const small = h("button", { type: "button", className: "small phone", onclick: () => see(n) }, `See page ${row.page}`);
  const on = h("button", { type: "button", className: "small", onclick: () => next(n) }, "Next clause");
  return h("span", { className: "buttons" }, row.label === "missing" || !row.page ? null : small, n < rows.length - 1 ? on : null);
}

function move(event) {
  const step = { ArrowDown: 1, ArrowUp: -1 }[event.key];
  const titles = items.map((element) => element.querySelector("button"));
  const to = titles[titles.indexOf(event.target) + step];
  if (!step || !to || !titles.includes(event.target)) return;
  event.preventDefault();
  to.focus();
}

function pickPage(number) {
  const n = rows.findIndex((row) => row.label !== "matches" && row.label !== "missing" && row.page === number);
  if (n < 0 || n === opened) goToPage(number);
  else choose(n);
}

// The names of the clauses to look at, by page, for the small pages at the edge.
function markedPages() {
  const marked = new Map();
  for (const row of rows) {
    if (row.label === "matches" || row.label === "missing" || !row.page) continue;
    marked.set(row.page, [...(marked.get(row.page) ?? []), title(row)]);
  }
  return marked;
}

export function showResult(found) {
  const parts = groups(found.clauses.map((row) => ({ ...row, page: row.page && Number(row.page) })));
  rows = parts.flatMap((part) => part.rows);
  marks = found.marks;
  items = rows.map((row, n) => item(row, marks[row.clause], () => choose(n === opened ? -1 : n), buttons(row, n)));
  const left = [...items];
  const unread = unreadText(found.unread);
  at("title").textContent = heading(rows);
  at("list").replaceChildren(
    ...(unread ? [h("p", { className: "miss" }, unread)] : []),
    ...parts.map((part) => section(part.name, left.splice(0, part.rows.length))),
    h("p", { className: "soft" }, "Only these eight clauses are checked. ", BESIDE),
  );
  write(rows.filter((row) => row.label === "differs" || row.label === "missing"), marks);
  showPages(found.sizes, markedPages(), pickPage);
  at("side").scrollTop = 0; // the last result can have left it at its end
  choose(0, true);
}

// With another width every page has another height, so the place must be found again.
function followWidth() {
  let width = innerWidth;
  addEventListener("resize", () => {
    if (innerWidth !== width && opened >= 0) choose(opened, true);
    width = innerWidth;
  });
}

export function setUpResult() {
  followWidth();
  at("list").addEventListener("keydown", move);
  at("back").onclick = () => {
    document.body.classList.remove("see");
    calm();
    items[opened]?.querySelector("button").focus();
  };
}
