// Runs the Python of the online page in Node and compares it with the check on the computer.
//
// First run "uv run python -m evals.demo_page": it makes both the folder python/ and data.json,
// where the recorded rows come from the Python of the computer. Without them this test is skipped.
import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { test } from "node:test";
import { fileURLToPath } from "node:url";
import { start } from "./checker.js";

const page = new URL("../dist-demo/", import.meta.url);
const made = new URL("../../evals/agreements/made/", import.meta.url);
const built = existsSync(new URL("python/code.zip", page));

test("the browser's Python gives the same results as the computer", { skip: !built }, async () => {
  const folder = new URL("python/", page);
  const { loadPyodide } = await import(new URL("pyodide.mjs", folder));
  const read = (name) => new Uint8Array(readFileSync(new URL(name, folder)));
  const check = await start(loadPyodide, read, { indexURL: fileURLToPath(folder) });
  const { agreements } = JSON.parse(readFileSync(new URL("data.json", page), "utf8"));
  assert.ok(agreements.length);
  for (const { name, rows } of agreements) {
    const heard = [];
    const found = check(new Uint8Array(readFileSync(new URL(`${name}.pdf`, made))), (n) => heard.push(n));
    assert.deepEqual(found.clauses, rows.map(({ expected, ...row }) => row), name);
    assert.equal(heard.length, found.pages);
  }
  const broken = check(new TextEncoder().encode("%PDF-1.7 nothing"), () => {});
  assert.equal(broken.error, "cannot open");
});
