// Tests for the easy sentences of the result. Run by "npm test" in web/.
//
// The sentences must say the same as the result of the Python code, so each kind of reason of
// app/check.py is here, and the rules must be the ones of data/protected.csv.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { AMOUNTS, heading, letter, says, short } from "./plain.js";

const REPAIRS = "Free repair of defects reported within 5 years from possession";
const differs = (reason, more = {}) => ({ label: "differs", clause: "defects", rule: REPAIRS, reason, ...more });

test("two amounts of the same kind become one easy sentence", () => {
  const row = differs("It says 2 years, the rule 5 years.");
  assert.equal(short(row), "|2 years|, the rule is 5");
  assert.equal(says(row), "Repairs are free for |2 years|.");
});

test("an amount of another kind is only repeated, because it may be about something else", () => {
  const row = differs("It says 7 days, the rule 5 years.");
  assert.equal(says(row), "This sentence says |7 days|.");
  assert.equal(short(row), "|7 days|, the rule is 5 years");
});

test("the wrong words of the agreement are named when we know them", () => {
  const reason = { label: "differs", clause: "force majeure", rule: "", reason: "A strike is not a reason in the rule." };
  assert.equal(short(reason, { words: "strikes" }), "Adds |strikes|");
  assert.equal(says(reason, { words: "strikes" }), "The builder may be late because of |strikes|.");
  assert.equal(short(differs("Parts are missing."), { lacks: ["number", "floor", "size"] }), "No number, floor or size");
});

test("without words the page says only what the code knows", () => {
  const row = differs("It says the opposite.");
  assert.equal(short(row), "Goes against the rule");
  assert.equal(says(row), "It says the opposite.");
});

test("every rule with an amount is still a rule of the data", () => {
  const rules = readFileSync(new URL("../../data/protected.csv", import.meta.url), "utf8");
  for (const rule of Object.keys(AMOUNTS)) assert.ok(rules.includes(rule), rule);
});

test("the heading counts what to ask and never promises more than the clauses", () => {
  const rows = (...labels) => labels.map((label) => ({ label }));
  assert.equal(heading(rows("matches", "matches")), "These two clauses match the rules");
  assert.equal(heading(rows("matches", "not sure")), "Read one clause yourself before you sign");
  assert.equal(heading(rows("missing", "differs", "not sure")), "Ask about two things before you sign");
});

test("the message names the page, the rule and the source, and has no marks in it", () => {
  const text = letter([differs("It says 2 years, the rule 5 years.", { page: 9, doc_title: "Act", rule_page: 12 })]);
  assert.match(text, /1\. Free repairs, page 9: 2 years, the rule is 5\.\n {3}Rule: Free repair/);
  assert.match(text, /Source: Act, page 12\./);
  assert.ok(!text.includes("|"));
});
