// Tests that the page, the report and the demo page say what "Matches" does not promise.
//
// Run it with: npm test. In an attack test, other sentences of an agreement changed a clause and
// the result stayed "Matches". Code cannot judge every other sentence, so the user must know it.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { buildReport } from "./report.js";
import { LABELS, READ_ALL } from "./words.js";

const read = (file) => readFileSync(new URL(file, import.meta.url), "utf8");

test("the meaning of Matches says that another sentence can change the clause", () => {
  assert.match(READ_ALL, /Another sentence in your agreement can still change it/);
  assert.ok(LABELS.matches.means.includes(READ_ALL));
});

test("the page and the demo page show it beside the results", () => {
  assert.match(read("./Results.jsx"), /\{READ_ALL\}/);
  for (const file of ["./App.jsx", "../demo/Demo.jsx"]) assert.match(read(file), /<Results /);
});

test("the report shows it, also above the results", () => {
  const html = buildReport({ rows: [], name: "a.pdf", checkedBy: "code only" }, "today");
  assert.equal(html.split(READ_ALL).length - 1, 2);
});
