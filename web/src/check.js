// Sends the PDF to the web API and returns the eight results and what did the check.
//
// App.jsx calls checkFile(), and ask.js uses send() for a question. Every error has a message that
// the user can understand.
import { MOST_BYTES } from "./words.js";

// `field` must be in a good reply, so a strange reply ends in a message and not in an empty page.
export async function send(address, type, body, field) {
  const headers = { "Content-Type": type };
  const reply = await fetch(address, { method: "POST", headers, body }).catch(() => {
    throw new Error("We could not reach the checker. Is it running? Please try again.");
  });
  const answer = await reply.json().catch(() => ({}));
  if (!reply.ok || !answer[field]) {
    throw new Error(answer.detail ?? "Something went wrong. Please try again.");
  }
  return answer;
}

export async function checkFile(file) {
  // The server checks this too. Here the user hears it before a long upload.
  if (file.size > MOST_BYTES) {
    throw new Error(`This file is too large. The limit is ${MOST_BYTES / 1024 ** 2} MB.`);
  }
  return send("/check", "application/pdf", file, "clauses");
}
