// Sends the PDF, and later the thumbs up or down, to the web API.
//
// App.jsx and Vote.jsx call it. Every error has a message that the user can understand.
import { MOST_BYTES } from "./words.js";

export async function sendVote(vote) {
  const headers = { "Content-Type": "application/json" };
  const body = JSON.stringify(vote);
  const reply = await fetch("/feedback", { method: "POST", headers, body }).catch(() => null);
  return Boolean(reply?.ok);
}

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
