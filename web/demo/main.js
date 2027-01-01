// Fills the demo page: reads data.json once and puts each part into its box in index.html.
//
// evals/demo_page.py copies this file, its helpers and src/words.js into one folder.
import { questions, scores } from "./answers.js";
import { agreements, example } from "./checks.js";
import { h } from "./dom.js";

const fill = (id, parts) => document.getElementById(id).replaceChildren(...[parts].flat());

function recorded({ check_run: check, answer_run: answers }) {
  return (
    `Agreements: recorded on ${check.date}, code version ${check.commit}, checked by code only. ${check.rule} ` +
    `Questions: recorded on ${answers.date}, code version ${answers.commit}, answered by ${answers.model}, ` +
    `marked by ${answers.judge}. ${answers.rule}`
  );
}

try {
  const data = await (await fetch("data.json")).json();
  fill("example", example(data.agreements));
  fill("agreements", agreements(data.agreements));
  fill("answers", questions(data.questions));
  fill("numbers", scores(data.scores));
  fill("recorded", recorded(data));
} catch {
  const text = "The recorded results did not load. Please load the page again.";
  fill("agreements", h("p", { className: "miss" }, text));
}
