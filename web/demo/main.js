// The page where a visitor checks a PDF: choose a file, wait, read the result.
//
// run.js does the check in the background, result.js shows the result and report.js makes the file
// to download. The PDF is only read into the memory of this browser.
import { h } from "./dom.js";
import { setUpMail } from "./mail.js";
import { downloadReport } from "./report.js";
import { setUpResult, showResult } from "./result.js";
import { check, prepare, stop } from "./run.js";
import { BROKEN, problem, refuse } from "./say.js";
import { CLAUSES, MOST_BYTES } from "./words.js";

const at = (id) => document.getElementById(id);
let turn = 0; // a stopped check must not show its result later
let done = null;

function show(state, error = "") {
  document.body.dataset.state = state;
  for (const part of document.querySelectorAll("[data-on]")) part.hidden = !part.dataset.on.includes(state);
  at("problem").replaceChildren(error && h("p", { className: "miss" }, error));
}

function startAgain(error = "") {
  show("start", error);
  at("file").value = ""; // so the same file can be chosen once more
}

function backToStart(error) {
  startAgain(error);
  at("file").focus();
}

function starting() {
  at("step").textContent = "Starting the checker";
  at("wait").textContent = "The first time this loads about 16 MB. Later it is faster.";
  at("sheets").replaceChildren();
  show("working");
  at("stop").focus();
}

// Each small page turns dark when it is read, so the visitor sees that the work goes on.
function reading(page, pages) {
  const sheets = at("sheets");
  sheets.classList.toggle("many", pages > 60);
  if (sheets.childElementCount !== pages) {
    sheets.replaceChildren(...Array.from({ length: pages }, () => h("i")));
    at("step").textContent = `Reading your ${pages} pages`;
  }
  sheets.children[page - 1].className = "read";
  at("wait").textContent = page === pages ? "Comparing the clauses with the rules" : `Page ${page} of ${pages}`;
}

function finish(name, found) {
  done = { rows: found.clauses, name, unread: found.unread ?? [], checkedBy: "code only" };
  at("name").textContent = name;
  show("result"); // first, because a hidden page has no size
  showResult(found);
  scrollTo(0, 0);
  at("title").focus({ preventScroll: true });
}

async function checkPdf(name, getBytes) {
  const mine = ++turn;
  starting();
  try {
    const bytes = new Uint8Array(await getBytes());
    const wrong = refuse(bytes);
    const found = wrong || (await check(bytes, reading));
    if (mine !== turn) return;
    if (wrong || found.error) backToStart(wrong || problem(found.error));
    else finish(name, found);
  } catch {
    if (mine === turn) backToStart(BROKEN);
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

function listen() {
  at("file").onclick = prepare;
  at("file").onchange = (event) => checkFile(event.target.files[0]);
  for (const example of at("examples").querySelectorAll("button")) {
    example.onclick = () => checkPdf(`${example.value}.pdf`, () => load(`examples/${example.value}.pdf`));
  }
  at("again").onclick = () => backToStart();
  at("stop").onclick = () => {
    turn++;
    stop();
    backToStart();
  };
  at("report").onclick = () => downloadReport(done);
}

// The whole window takes the file, because a PDF dropped beside the box would replace the page.
function listenForDrops() {
  const over = (yes) => at("sheet").classList.toggle("over", yes);
  addEventListener("dragover", (event) => {
    event.preventDefault();
    over(true);
  });
  addEventListener("dragleave", () => over(false));
  addEventListener("drop", (event) => {
    event.preventDefault();
    over(false);
    if (document.body.dataset.state !== "working") checkFile(event.dataTransfer.files[0]);
  });
}

async function tellScore() {
  const { scores } = await (await fetch("data.json")).json();
  const { score } = scores.find(({ name }) => name === "Public blank agreements, by code alone");
  at("real").textContent = `It can be wrong. On blank agreements of real builders, ${score.replace("/", " of ")} results were right.`;
}

at("clauses").replaceChildren(...Object.values(CLAUSES).map((name) => h("li", {}, name)));
startAgain();
listen();
listenForDrops();
setUpMail();
setUpResult();
tellScore().catch(() => {}); // the link to all scores stays
