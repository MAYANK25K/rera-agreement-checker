// Sends a question to the web API, and prepares the text of the answer for the page.
//
// Ask.jsx calls it. The model writes stars for bold words and for lists, and a reader should not
// see them as stars.
import { send } from "./check.js";

export function askQuestion(question) {
  return send("/ask", "application/json", JSON.stringify({ question }), "status");
}

// Cuts the text at **bold** marks: every second part is bold. The words stay as they are.
export function boldParts(text) {
  return text.replace(/^([ \t]*)[*-][ \t]+/gm, "$1\u2022 ").split(/\*\*(.+?)\*\*/);
}
