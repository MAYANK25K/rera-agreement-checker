// Tests the report that the user downloads.
//
// Run it with: npm test. The text comes from a PDF that anybody can write, so it must never
// become a part of the web page.
import assert from "node:assert/strict";
import { test } from "node:test";
import { buildReport } from "./report.js";
import { WARNING } from "./words.js";

const row = {
  clause: "defects",
  label: "differs",
  quote: "within a period of two years",
  page: 8,
  reason: "It says 2 years, the rule 5 years.",
  rule: "Free repair for 5 years",
  rule_quote: "within a period of five years",
  rule_page: 15,
  doc_title: "RERA Act 2016",
  doc_link: "https://example.org/act.pdf",
};
const missing = { ...row, label: "missing", quote: "", page: null };

test("the report has the result, both texts, their pages and the warning", () => {
  const by = "code and model-x.gguf, prompt clause-4";
  const html = buildReport({ rows: [row], name: "my.pdf", checkedBy: by }, "27 December 2026");
  const wanted = [`Checked by: ${by}`, "Differs", row.quote, "page 8", row.rule_quote, "page 15", "my.pdf", WARNING];
  for (const text of wanted) assert.ok(html.includes(text), text);
});

test("a clause that is not there says so", () => {
  const html = buildReport({ rows: [missing], name: "my.pdf", checkedBy: "code only" }, "today");
  assert.ok(html.includes("We did not find this in your agreement."));
  assert.ok(!html.includes("null"));
});

test("pages with words that we could not read are named", () => {
  const html = (unread) => buildReport({ rows: [row], name: "a", checkedBy: "b", unread }, "today");
  assert.ok(html([3, 7]).includes("Pages 3, 7 have words that we could not read"));
  assert.ok(!html([]).includes("could not read"));
});

test("text from the PDF and the file name stay text", () => {
  const bad = `<img src=x onerror="alert('1')">&`;
  const html = buildReport(
    { rows: [{ ...row, quote: bad, reason: bad }], name: bad, checkedBy: bad },
    "today",
  );
  assert.ok(!html.includes("<img"));
  assert.ok(html.includes("&lt;img src=x onerror=&quot;alert(&#39;1&#39;)&quot;&gt;&amp;"));
});
