// The whole page: check a PDF, see the table, download the report, or ask about the rules.
//
// main.jsx shows it. check.js talks to the web API, Results.jsx draws the table, report.js
// makes the report and Ask.jsx is the part for questions.
import { useState } from "react";
import { Ask } from "./Ask.jsx";
import { checkFile } from "./check.js";
import { downloadReport } from "./report.js";
import { Legend, Results } from "./Results.jsx";
import { Vote } from "./Vote.jsx";
import { CHECKING, LABELS, MOST_BYTES, WARNING, unreadText } from "./words.js";

function count(rows) {
  return Object.entries(LABELS)
    .map(([label, { word }]) => `${word}: ${rows.filter((row) => row.label === label).length}`)
    .join(", ");
}

function Upload({ busy, onCheck }) {
  const send = (event) => {
    event.preventDefault();
    if (busy) return;
    onCheck(event.target.elements.file.files[0]);
  };
  return (
    <form onSubmit={send}>
      <label htmlFor="file">Your agreement for sale (PDF, up to {MOST_BYTES / 1024 ** 2} MB)</label>
      <input id="file" name="file" type="file" accept="application/pdf,.pdf" required />
      {/* Not "disabled": that would take the keyboard focus away during the check. */}
      <button type="submit" aria-disabled={busy}>
        {busy ? "Checking..." : "Check my agreement"}
      </button>
      <p className="small">Your file is not saved. It is gone as soon as the check ends.</p>
    </form>
  );
}

function Intro() {
  return (
    <>
      <h1>Check your flat agreement</h1>
      <p>
        For flat buyers in Maharashtra. We compare eight clauses that protect you with the RERA
        rules. You can also <a href="#ask">ask a question about the rules</a>.
      </p>
      <p className="warning">{WARNING}</p>
    </>
  );
}

// The empty status and alert boxes stay on the page, so a screen reader reads each new text.
function Outcome({ busy, error, done }) {
  return (
    <>
      <div role="alert">{error && <p className="error">{error}</p>}</div>
      <p role="status" className="count">
        {busy ? CHECKING : done && count(done.rows)}
      </p>
      {done && (
        <>
          <p className="small">
            File: {done.name}. Checked by: {done.checkedBy}
          </p>
          {done.unread.length > 0 && <p className="warning">{unreadText(done.unread)}</p>}
          <Results rows={done.rows} />
          <button type="button" onClick={() => downloadReport(done)}>
            Download the report
          </button>
          <Vote key={done.id} id={done.id} rows={done.rows} />
        </>
      )}
    </>
  );
}

export function App() {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [done, setDone] = useState(null);

  async function start(file) {
    setBusy(true);
    setError("");
    setDone(null);
    try {
      const answer = await checkFile(file);
      const { id, clauses: rows, checked_by: checkedBy, unread = [] } = answer;
      setDone({ id, name: file.name, rows, checkedBy, unread });
    } catch (problem) {
      setError(problem.message);
    }
    setBusy(false);
  }

  return (
    <main>
      <Intro />
      <Upload busy={busy} onCheck={start} />
      <Outcome busy={busy} error={error} done={done} />
      <h2>What the four results mean</h2>
      <Legend />
      <Ask />
    </main>
  );
}
