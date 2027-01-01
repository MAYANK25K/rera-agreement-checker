// Makes the report that the user downloads: one HTML file, ready to print.
//
// App.jsx calls downloadReport(). Nothing is sent to the server. All text from the PDF goes
// through safe(), so it is shown as text and can never run as a part of the page.
import { LABELS, NOT_FOUND, READ_ALL, WARNING, clauseName, labelWord, unreadText } from "./words.js";

const STYLE = `body{font:16px/1.5 system-ui,sans-serif;max-width:46rem;margin:2rem auto;padding:0 1rem;
overflow-wrap:anywhere}
section{border-top:1px solid #777;padding:.5rem 0;break-inside:avoid}
h2{font-size:1.1rem;margin:.5rem 0}blockquote{margin:.25rem 0 1rem;white-space:pre-wrap}
.warning{border:2px solid #222;padding:.5rem 1rem;font-weight:bold}`;

const MARKS = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
const safe = (text) => String(text).replace(/[&<>"']/g, (mark) => MARKS[mark]);

function section(row) {
  const place = row.page ? ` (page ${safe(row.page)})` : "";
  return `<section>
<h2>${safe(clauseName(row.clause))}: ${safe(labelWord(row.label))}</h2>
<p>${safe(row.reason)}</p>
<strong>Your agreement${place}</strong>
<blockquote>${safe(row.quote || NOT_FOUND)}</blockquote>
<strong>The rule: ${safe(row.rule)}</strong>
<blockquote>${safe(row.rule_quote)}</blockquote>
<p>Source: ${safe(row.doc_title)}, page ${safe(row.rule_page)}<br>${safe(row.doc_link)}</p>
</section>`;
}

export function buildReport({ rows, name, checkedBy, unread = [] }, date) {
  const meanings = Object.values(LABELS).map((label) => `<li>${label.word}: ${label.means}</li>`);
  return `<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Agreement check</title><style>${STYLE}</style></head><body>
<h1>Agreement check</h1>
<p>File: ${safe(name)}<br>Date: ${safe(date)}<br>Checked by: ${safe(checkedBy)}</p>
<p class="warning">${WARNING}</p>
${unread.length ? `<p class="warning">${safe(unreadText(unread))}</p>` : ""}
<ul>${meanings.join("")}</ul>
<p>A clause can say what the rules ask for. ${READ_ALL}</p>
${rows.map(section).join("\n")}
</body></html>`;
}

export function downloadReport(done) {
  const date = new Date().toLocaleDateString("en-IN", { dateStyle: "long" });
  const file = new Blob([buildReport(done, date)], { type: "text/html" });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(file);
  link.download = "agreement-check.html";
  link.click();
  // The browser needs a moment to start the download before the address may go away.
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
}
