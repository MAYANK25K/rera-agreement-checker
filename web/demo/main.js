// The page where a visitor checks a PDF: choose a file, wait, read the result.
//
// run.js does the check in the background, results.js draws the result and report.js makes the
// file to download. The PDF is only read into the memory of this browser.
import { h } from "./dom.js";
import { downloadReport } from "./report.js";
import { result } from "./results.js";
import { check, prepare, stop } from "./run.js";
import { BROKEN, problem, refuse } from "./say.js";
import { CLAUSES, MOST_BYTES } from "./words.js";

const at = (id) => document.getElementById(id);
const button = (className, text, onclick) => h("button", { className, type: "button", onclick }, text);
let turn = 0; // a stopped check must not show its result later

function show(state, error = "") {
  at("start").hidden = state === "result";
  at("result").hidden = state !== "result";
  at("choose").hidden = state !== "choose";
  at("working").hidden = state !== "working";
  at("problem").replaceChildren(error && h("p", { className: "miss" }, error));
}

function again() {
  show("choose");
  at("file").value = ""; // so the same file can be chosen once more
  at("file").focus();
}

function starting() {
  at("step").textContent = "Starting the checker";
  at("wait").textContent = "The first time this loads about 16 MB. Later it is faster.";
  at("bar").removeAttribute("value");
  show("working");
  at("stop").focus();
}

function reading(page, pages) {
  if (page === 1) at("step").textContent = `Reading ${pages} pages and comparing the clauses`;
  at("wait").textContent = `Page ${page} of ${pages}`;
  at("bar").max = pages;
  at("bar").value = page;
}

function finish(name, found) {
  const done = { rows: found.clauses, name, unread: found.unread ?? [], checkedBy: "code only" };
  at("result").replaceChildren(
    ...result(
      done,
      button("button", "Check another agreement", again),
      button("plain", "Download the report", () => downloadReport(done)),
    ),
  );
  show("result");
  at("result-title").focus();
  scrollTo(0, 0);
}

async function checkPdf(name, getBytes) {
  const mine = ++turn;
  starting();
  try {
    const bytes = new Uint8Array(await getBytes());
    const wrong = refuse(bytes);
    const found = wrong || (await check(bytes, reading));
    if (mine !== turn) return;
    if (wrong || found.error) show("choose", wrong || problem(found.error));
    else finish(name, found);
  } catch {
    if (mine === turn) show("choose", BROKEN);
  }
}

// One byte more than the limit is enough to refuse a huge file without reading all of it.
const checkFile = (file) =>
  file && checkPdf(file.name, () => file.slice(0, MOST_BYTES + 1).arrayBuffer());

async function load(address) {
  const reply = await fetch(address);
  if (!reply.ok) throw new Error(`${address} did not load`);
  return reply.arrayBuffer();
}

const checkExample = (name) =>
  checkPdf(`${name}.pdf, which we made with invented names`, () => load(`examples/${name}.pdf`));

function listen() {
  at("file").onclick = prepare;
  at("file").onchange = (event) => checkFile(event.target.files[0]);
  for (const example of at("examples").querySelectorAll("button")) {
    example.onclick = () => checkExample(example.value);
  }
  at("stop").onclick = () => {
    turn++;
    stop();
    again();
  };
  // The whole window takes the file, because a PDF dropped beside the box would replace the page.
  addEventListener("dragover", (event) => {
    event.preventDefault();
    at("sheet").classList.add("over");
  });
  addEventListener("dragleave", () => at("sheet").classList.remove("over"));
  addEventListener("drop", (event) => {
    event.preventDefault();
    at("sheet").classList.remove("over");
    if (at("working").hidden) checkFile(event.dataTransfer.files[0]);
  });
}

async function tellScore() {
  const { scores } = await (await fetch("data.json")).json();
  const { score } = scores.find(({ name }) => name === "Public blank agreements, by code alone");
  at("real").textContent = `It can be wrong. On blank agreements of real builders, ${score.replace("/", " of ")} results were right.`;
}

at("clauses").append(...Object.values(CLAUSES).map((name) => h("li", {}, name)));
listen();
tellScore().catch(() => {}); // the link to all scores stays
