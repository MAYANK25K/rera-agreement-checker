// Tests for what the page says about a wrong file. Run by "npm test" in web/. The fixed words are in web/src, so the
// page's own import of "./words.js" is answered with that file.
import assert from "node:assert/strict";
import { registerHooks } from "node:module";
import { test } from "node:test";

registerHooks({
  resolve: (name, context, next) => next(name === "./words.js" ? "../src/words.js" : name, context),
});
const { problem, refuse } = await import("./say.js");

const bytes = (text) => new TextEncoder().encode(text);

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
