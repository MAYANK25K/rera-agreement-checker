// The recorded questions, which open one by one, and the scores with their weak spots.
//
// main.js puts both on the page. Every number comes from data.json, and the bar is only a second
// way to see the same number.
import { badge, blocks, h, source, withMarks } from "./dom.js";

const bold = (parts) => parts.map((part, n) => (n % 2 ? h("strong", {}, part) : part));

const answer = (text) =>
  blocks(text).map(({ item, parts }) => h("p", { className: item ? "item" : "" }, bold(parts)));

const quote = (q) =>
  h(
    "div",
    { className: "paper" },
    h("blockquote", {}, `[${q.number}] `, withMarks(q.quote)),
    source(q.doc_title, q.doc_link, q.page),
  );

function question(q, n) {
  const quotes = q.quotes.length ? q.quotes.map(quote) : [h("p", {}, "No quotes, because there is no answer.")];
  return h(
    "details",
    { open: n === 0 },
    h("summary", {}, h("span", {}, q.question), badge(q.label, q.word)),
    h(
      "div",
      { className: "both" },
      h("section", {}, h("h3", {}, "The answer"), answer(q.answer)),
      h("section", {}, h("h3", {}, "The quotes"), quotes),
    ),
    h("p", { className: "means" }, h("strong", {}, "Needed in the answer: "), q.facts),
    h("p", { className: "means" }, h("strong", {}, "What the second model said: "), q.reason),
  );
}

export const questions = (list) => list.map(question);

function score({ name, score: text, weak }) {
  const [right, all] = text.split("/").map(Number);
  // "Not saved yet" has no numbers, so it gets no bar.
  const bar = h("span", { className: "bar", ariaHidden: "true" }, h("span"));
  bar.firstChild.style.width = `${all ? (100 * right) / all : 0}%`;
  return h(
    "li",
    {},
    h("h3", {}, name),
    h("p", { className: "number" }, all ? `${right} of ${all}` : text),
    bar,
    h("p", { className: "weak" }, weak),
  );
}

export const scores = (list) => h("ul", { className: "scores" }, list.map(score));
