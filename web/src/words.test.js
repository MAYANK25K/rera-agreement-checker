// Tests that the page, the report and the demo page say what "Matches" does not promise.
//
// Run it with: npm test. In an attack test, other sentences of an agreement changed a clause and
// the result stayed "Matches". Code cannot judge every other sentence, so the user must know it.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { buildReport } from "./report.js";
import { BESIDE, LABELS, READ_ALL, VOTES } from "./words.js";

const read = (file) => readFileSync(new URL(file, import.meta.url), "utf8");

test("the meaning of Matches says that another sentence can change the clause", () => {
  assert.match(READ_ALL, /Another sentence in your agreement can still change it/);
  assert.ok(BESIDE.includes(READ_ALL));
  assert.ok(LABELS.matches.means.includes(READ_ALL));
});

test("the page and the demo page show it beside the results", () => {
  assert.match(read("./Result.jsx"), /import\("\.\.\/demo\/result\.js"\)/);
  assert.match(read("./App.jsx"), /<Result /);
  assert.match(read("../demo/checks.js"), /h\("p", .*, BESIDE\)/);
  assert.match(read("../demo/result.js"), /h\("p", [^)]*, BESIDE\)/);
});

test("the report shows it, also above the results", () => {
  const html = buildReport({ rows: [], name: "a.pdf", checkedBy: "code only" }, "today");
  assert.equal(html.split(READ_ALL).length - 1, 2);
});

test("a result and an answer have their own reasons and the same kinds of words", () => {
  assert.deepEqual(Object.keys(VOTES.check), Object.keys(VOTES.answer));
  const all = [...VOTES.check.reasons, ...VOTES.answer.reasons];
  assert.equal(new Set(all).size, all.length);
  assert.match(read("./Result.jsx"), /<Vote [^>]*about="check"/);
  assert.match(read("./Ask.jsx"), /<Vote [^>]*about="answer"/);
});
