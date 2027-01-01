// Sends the PDF, and later the thumbs up or down, to the web API.
//
// App.jsx calls checkFile(), Vote.jsx sendVote(), and ask.js uses send() for a question. Every error
// has a message that the user can understand.
import { MOST_BYTES } from "./words.js";

export async function sendVote(vote) {
  const headers = { "Content-Type": "application/json" };
  const body = JSON.stringify(vote);
  const reply = await fetch("/feedback", { method: "POST", headers, body }).catch(() => null);
  return Boolean(reply?.ok);
}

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
