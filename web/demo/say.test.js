// Tests for what the page says. Run by "npm test" in web/. The fixed words are in web/src, so the
// page's own import of "./words.js" is answered with that file.
import assert from "node:assert/strict";
import { registerHooks } from "node:module";
import { test } from "node:test";

registerHooks({
  resolve: (name, context, next) => next(name === "./words.js" ? "../src/words.js" : name, context),
});
const { headline, problem, problemsFirst, refuse } = await import("./say.js");

const rows = (...labels) => labels.map((label) => ({ label }));
const bytes = (text) => new TextEncoder().encode(text);

test("the headline counts every clause that the buyer must look at", () => {
  assert.equal(headline(rows("matches", "matches")), "All 2 clauses match the rules");
  assert.equal(headline(rows("matches", "not sure")), "1 of 2 clauses needs your attention");
  assert.equal(headline(rows("missing", "differs", "matches")), "2 of 3 clauses need your attention");
});

test("problems come first and the order inside a label stays", () => {
  const sorted = problemsFirst(rows("matches", "not sure", "missing", "differs"));
  assert.deepEqual(sorted, rows("differs", "missing", "not sure", "matches"));
});

test("a wrong file is refused before the check, with the reason", () => {
  assert.match(refuse(bytes("")), /empty/);
  assert.match(refuse(bytes("PK hello")), /not a PDF/);
  assert.match(refuse(new Uint8Array(20 * 1024 * 1024 + 1)), /20 MB/);
  assert.equal(refuse(bytes("x\n%PDF-1.7")), "");
});

test("a scan gets its own message and an unknown problem still gets one", () => {
  assert.match(problem("no text"), /scan/);
  assert.match(problem("KeyError"), /went wrong/);
});
