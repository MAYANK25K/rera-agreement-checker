// The window with the message to the builder. The visitor can change it and copy it.
//
// main.js calls setUpMail() once and write() for each result. Nothing is sent from here.
import { letter } from "./plain.js";

const at = (id) => document.getElementById(id);

export function write(rows, marks) {
  at("write").hidden = !rows.length;
  at("text").value = letter(rows, marks);
}

async function copy() {
  try {
    await navigator.clipboard.writeText(at("text").value);
    at("copy").textContent = "Copied";
  } catch {
    at("text").select(); // some browsers do not allow it, and then the visitor can press Ctrl+C
    at("copy").textContent = "Press Ctrl+C to copy";
  }
}

export function setUpMail() {
  at("write").onclick = () => {
    at("copy").textContent = "Copy the message";
    at("mail").showModal();
    at("text").scrollTop = 0;
    at("copy").focus();
  };
  at("copy").onclick = copy;
  at("close").onclick = () => at("mail").close();
}
