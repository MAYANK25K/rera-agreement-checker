// Tests for the parts of the demo page that only work with text. Run by "npm test" in web/.
import assert from "node:assert/strict";
import { test } from "node:test";
import { blocks, marked } from "./dom.js";

test("amounts in words and in digits are marked", () => {
  assert.deepEqual(marked("within three months from the date"), ["within ", "three months", " from the date"]);
  assert.deepEqual(marked("a cap of 3% here"), ["a cap of ", "3%", " here"]);
  assert.equal(marked("the next 3 (three) months cause")[1], "3 (three) months");
  assert.equal(marked("forty-five days")[1], "forty-five days");
});

test("a text without an amount stays one part", () => {
  assert.deepEqual(marked("The promoter shall form a society."), ["The promoter shall form a society."]);
  assert.equal(marked("one yearly statement").length, 1);
});

test("the answer becomes lines, with list items and bold parts", () => {
  const [first, second] = blocks("Yes.\n\n*   **Limit:** ten");
  assert.deepEqual(first, { item: false, parts: ["Yes."] });
  assert.deepEqual(second, { item: true, parts: ["", "Limit:", " ten"] });
});
