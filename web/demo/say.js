// What the page says: before the check, during it, when it fails, and above the result.
//
// main.js and results.js use it. Nothing here touches the page, so say.test.js can test it in Node.
import { MOST_BYTES } from "./words.js";

// The kinds come from app/check_file.py.
const PROBLEMS = {
  "no text": "We found no text in this PDF. It may be a scan or a photo, and we cannot read those. Ask the builder for the typed PDF.",
  "cannot open": "We could not open this PDF. It may be damaged or need a password.",
  "too many pages": "This PDF is too long. The limit is 200 pages.",
};
export const BROKEN =
  "The checker did not start or stopped in the middle. Check your connection and use a new version of Chrome, Edge, Firefox or Safari, then try again.";

export const problem = (kind) => PROBLEMS[kind] ?? "Something went wrong with this PDF. Please try another copy of it.";

// Says what is wrong with a file before Python starts, or "".
export function refuse(bytes) {
  if (!bytes.length) return "This file is empty. Choose your agreement as a PDF.";
  if (bytes.length > MOST_BYTES) return `This file is too large. The limit is ${MOST_BYTES / 1024 ** 2} MB.`;
  // Some programs write a few bytes before this mark, and PDF readers allow that.
  const first = new TextDecoder("latin1").decode(bytes.subarray(0, 1024));
  return first.includes("%PDF-") ? "" : "This file is not a PDF. Choose a PDF file.";
}

const ORDER = ["differs", "missing", "not sure", "matches"];
export const problemsFirst = (rows) => [...rows].sort((a, b) => ORDER.indexOf(a.label) - ORDER.indexOf(b.label));

export function headline(rows) {
  const look = rows.filter((row) => row.label !== "matches").length;
  if (!look) return `All ${rows.length} clauses match the rules`;
  return `${look} of ${rows.length} clauses ${look === 1 ? "needs" : "need"} your attention`;
}
