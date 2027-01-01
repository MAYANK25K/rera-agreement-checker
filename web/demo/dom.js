// Small helpers to build the page: one for elements, and two that cut a text into parts.
//
// All text goes in as text and never as HTML, so nothing in a quote can run as part of the page.
// marked() and blocks() do not touch the page, so dom.test.js can test them in Node.
const NUMBER =
  "\\d+(?:\\.\\d+)?|one|two|three|four|five|six|seven|ten|twelve|fifteen|thirty|forty[- ]five|sixty";
const UNIT = "%|per ?cent|days?|weeks?|months?|years?|defaults?|instalments?";
const AMOUNT = new RegExp(`((?:${NUMBER}) ?(?:\\([^)]{1,20}\\) ?)?(?:${UNIT})(?![a-z]))`, "i");

export function h(tag, props = {}, ...children) {
  const element = Object.assign(document.createElement(tag), props);
  element.append(...children.flat().filter((child) => child !== null && child !== undefined));
  return element;
}

// "within three months from" gives ["within ", "three months", " from"]: every second part is an
// amount. These words decide most clauses, so the page marks them.
export const marked = (text) => text.split(AMOUNT);

export const withMarks = (text) =>
  marked(text).map((part, n) => (n % 2 ? h("mark", {}, part) : part));

// The model writes "**bold**" and lines that start with "*". Gives [{item, parts}], and every
// second part is bold.
export function blocks(text) {
  return text
    .split(/\n+/)
    .map((line) => line.trim())
    .filter(Boolean)
    .map((line) => ({
      item: /^([*-]|\d+\.) /.test(line),
      parts: line.replace(/^[*-] +/, "").split("**"),
    }));
}

export const source = (title, link, page) =>
  h(
    "p",
    { className: "source" },
    h("a", { href: link, target: "_blank", rel: "noreferrer" }, title),
    `, page ${page}`,
  );

export const badge = (label, word) =>
  h("span", { className: `badge ${label.replace(" ", "-")}` }, word);
