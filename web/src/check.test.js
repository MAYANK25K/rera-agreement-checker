// Tests what the page gets from the web API.
//
// Run it with: npm test. No server is needed, because fetch is replaced here.
import assert from "node:assert/strict";
import { test } from "node:test";
import { checkFile, sendVote } from "./check.js";
import { CHECKING } from "./words.js";

test("the page gets the results and what did the check", async (t) => {
  const answer = { clauses: [{ clause: "defects" }], checked_by: "code only" };
  t.mock.method(globalThis, "fetch", async () => ({ ok: true, json: async () => answer }));
  assert.deepEqual(await checkFile({ size: 10 }), answer);
});

test("a vote is sent, and a server that is down gives false", async (t) => {
  const vote = { id: "1a2b3c4d", up: true };
  const sent = t.mock.method(globalThis, "fetch", async () => ({ ok: true }));
  assert.equal(await sendVote(vote), true);
  assert.deepEqual(JSON.parse(sent.mock.calls[0].arguments[1].body), vote);
  sent.mock.mockImplementation(async () => { throw new Error("down"); });
  assert.equal(await sendVote(vote), false);
});

test("the waiting text says how long it can take", () => {
  assert.match(CHECKING, /up to a minute/);
});
