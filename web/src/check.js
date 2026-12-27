// Sends the PDF to the web API and returns the eight results and what did the check.
//
// App.jsx calls it. Every error has a message that the user can understand.
import { MOST_BYTES } from "./words.js";

export async function checkFile(file) {
  // The server checks this too. Here the user hears it before a long upload.
  if (file.size > MOST_BYTES) {
    throw new Error(`This file is too large. The limit is ${MOST_BYTES / 1024 ** 2} MB.`);
  }
  const headers = { "Content-Type": "application/pdf" };
  const reply = await fetch("/check", { method: "POST", headers, body: file }).catch(() => {
    throw new Error("We could not reach the checker. Is it running? Please try again.");
  });
  const answer = await reply.json().catch(() => ({}));
  if (!reply.ok || !answer.clauses) {
    throw new Error(answer.detail ?? "Something went wrong. Please try again.");
  }
  return answer;
}
