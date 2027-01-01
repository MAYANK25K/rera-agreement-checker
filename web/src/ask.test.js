// Tests what is sent for a question, what comes back, and how the answer text is prepared.
//
// Run it with: npm test. No server is needed, because fetch is replaced here.
import assert from "node:assert/strict";
import { test } from "node:test";
import { askQuestion, boldParts } from "./ask.js";
import { MOST_LETTERS } from "./words.js";

const replies = (t, reply) => t.mock.method(globalThis, "fetch", async () => reply);

test("the question goes to the web API as JSON and the answer comes back", async (t) => {
  const answer = { status: "not found", answer: "I did not find this." };
  const sent = replies(t, { ok: true, json: async () => answer });
  assert.deepEqual(await askQuestion('Is "3%" allowed?'), answer);
  const [address, { body }] = sent.mock.calls[0].arguments;
  assert.equal(address, "/ask");
  assert.deepEqual(JSON.parse(body), { question: 'Is "3%" allowed?' });
});

test("the user reads the message of the server", async (t) => {
  replies(t, { ok: false, json: async () => ({ detail: "The model is not running." }) });
  await assert.rejects(askQuestion("Refund?"), /The model is not running/);
});

test("a reply without JSON or no server gives a clear message", async (t) => {
  replies(t, { ok: false, json: async () => JSON.parse("<html>") });
  await assert.rejects(askQuestion("Refund?"), /Something went wrong/);
  t.mock.method(globalThis, "fetch", async () => Promise.reject(new TypeError("down")));
  await assert.rejects(askQuestion("Refund?"), /could not reach/);
});

test("stars become bold words and list points, and other text stays", () => {
  assert.deepEqual(boldParts("At most **3%** [2]."), ["At most ", "3%", " [2]."]);
  assert.deepEqual(boldParts("Rules:\n*   one\n- two"), ["Rules:\n\u2022 one\n\u2022 two"]);
  assert.deepEqual(boldParts("5 * 3 - 2"), ["5 * 3 - 2"]);
});

test("the limit is the same as in app/question.py", () => {
  assert.equal(MOST_LETTERS, 500);
});
