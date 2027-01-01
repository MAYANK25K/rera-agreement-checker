// The right side of the page: the visitor's own agreement, with a marker on the chosen clause.
//
// result.js uses it, on the online page and in the app. run.js draws a page only when it comes near
// the screen, and a page that is far away is thrown out again, because a long agreement would fill
// the memory.
import { h } from "./dom.js";
import { sign, strong } from "./list.js";
import { short, title } from "./plain.js";
import { draw } from "./run.js";

const desk = document.getElementById("desk");
const pages = document.getElementById("pages");
const rail = document.getElementById("rail");
const slip = document.getElementById("slip");
const MOST_POINTS = 1800; // across one page, sharp enough for every screen
const still = matchMedia("(prefers-reduced-motion: reduce)");

async function paint(page) {
  const width = Math.min(MOST_POINTS, Math.round(page.clientWidth * devicePixelRatio));
  const picture = await draw(Number(page.dataset.n), width).catch(() => null);
  if (!picture || !page.near || page.querySelector("canvas")) return;
  const canvas = h("canvas", { width: picture.width, height: picture.height });
  const points = new Uint8ClampedArray(picture.pixels.buffer, picture.pixels.byteOffset, picture.pixels.length);
  canvas.getContext("2d").putImageData(new ImageData(points, picture.width, picture.height), 0, 0);
  page.prepend(canvas);
}

const near = new IntersectionObserver(
  (changes) => {
    for (const { target, isIntersecting } of changes) {
      target.near = isIntersecting;
      if (isIntersecting) paint(target);
      else target.querySelector("canvas")?.remove();
    }
  },
  { root: desk, rootMargin: "120% 0px" },
);

export function showPages(sizes, marked, pick) {
  near.disconnect();
  pages.replaceChildren(
    ...sizes.map(([width, height], n) => {
      const page = h("div", { className: "page", role: "img", ariaLabel: `Page ${n + 1} of your agreement` });
      page.dataset.n = n + 1;
      page.style.aspectRatio = `${width} / ${height}`;
      near.observe(page);
      return page;
    }),
  );
  rail.style.setProperty("--pages", sizes.length);
  rail.replaceChildren(
    ...sizes.map((_, n) => {
      const names = marked.get(n + 1);
      const tab = h("button", { type: "button", tabIndex: -1, title: `Page ${n + 1}${names ? `: ${names.join(", ")}` : ""}`, onclick: () => pick(n + 1) });
      tab.dataset.n = n + 1;
      tab.classList.toggle("marked", Boolean(names));
      return tab;
    }),
  );
}

// The whole agreement comes back clear, so the visitor can read around the clause.
export function calm() {
  desk.classList.remove("focus");
  slip.hidden = true;
}

export function clear() {
  calm();
  for (const old of pages.querySelectorAll(".line, .tag")) old.remove();
  for (const page of pages.querySelectorAll(".lit")) page.classList.remove("lit");
}

function scrollToPlace(page, top, jump) {
  const goal = page.offsetTop + (page.offsetHeight * top) / 100 - desk.clientHeight * 0.34;
  const way = goal - desk.scrollTop;
  // From far away we jump near first, because nobody wants to watch thirty pages fly by.
  if (Math.abs(way) > page.offsetHeight * 2) desk.scrollTop = goal - Math.sign(way) * page.offsetHeight * 0.6;
  desk.scrollTo({ top: goal, behavior: jump || still.matches ? "auto" : "smooth" });
}

export function goToPage(number) {
  calm();
  if (!pages.children[number - 1]) return; // the app can have a result without its pages
  scrollToPlace(pages.children[number - 1], 0, false);
}

const line = ([left, top, width, height], className) => {
  const element = h("div", { className: `line ${className}` });
  Object.assign(element.style, { left: `${left - 0.3}%`, top: `${top - 0.15}%`, width: `${width + 0.6}%`, height: `${height + 0.3}%` });
  return element;
};

function markPlace({ page, lines, word_lines: words }, row) {
  const sheet = pages.children[page - 1];
  const top = Math.min(...lines.map((box) => box[1]));
  sheet.style.setProperty("--from", `${top - 0.5}%`);
  sheet.style.setProperty("--to", `${Math.max(...lines.map((box) => box[1] + box[3])) + 0.5}%`);
  sheet.classList.add("lit");
  const fine = row.label === "matches";
  sheet.append(...lines.map((box) => line(box, fine ? "fine" : "")), ...(fine ? [] : words.map((box) => line(box, "key"))));
  return { sheet, top, left: Math.min(...lines.map((box) => box[0])) };
}

function showMissing(row, pagesRead) {
  slip.replaceChildren(
    h("p", { className: "slip-title" }, sign("missing"), h("span", {}, `We did not find this in your ${pagesRead} pages`)),
    h("p", {}, `${row.rule}.`),
    h("p", { className: "soft" }, "It may stand there in other words, or as a picture."),
  );
  slip.hidden = false;
}

export function point(row, mark = { places: [] }, jump = false) {
  clear();
  desk.classList.add("focus");
  const places = row.label === "missing" ? [] : mark.places.filter((place) => place.lines.length);
  if (!places.length) {
    if (row.label === "missing") showMissing(row, pages.children.length);
    else if (row.page) goToPage(row.page);
    return;
  }
  const marked = places.map((place) => markPlace(place, row));
  const { sheet, top, left } = marked[0];
  const text = row.label === "matches" ? " matches the rule" : `: ${short(row, mark).replace(/^[A-Z]/, (letter) => letter.toLowerCase())}`;
  const tag = h("div", { className: "tag" }, sign(row.label), h("span", {}, title(row), strong(text)));
  Object.assign(tag.style, { left: `${left - 0.3}%`, bottom: `${100 - top + 0.45}%` });
  sheet.append(tag);
  const key = places.findIndex((place) => place.word_lines.length);
  const shown = Math.max(0, key);
  scrollToPlace(marked[shown].sheet, key > 0 ? places[key].word_lines[0][1] : top, jump);
}

function followScroll() {
  const middle = desk.scrollTop + desk.clientHeight * 0.4;
  const now = [...pages.children].findLastIndex((page) => page.offsetTop <= middle);
  [...rail.children].forEach((tab, n) => tab.classList.toggle("now", n === Math.max(0, now)));
}

desk.addEventListener("scroll", followScroll);
for (const move of ["wheel", "touchmove"]) desk.addEventListener(move, calm, { passive: true });
