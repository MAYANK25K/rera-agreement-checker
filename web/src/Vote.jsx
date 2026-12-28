// Asks if the result was right: thumbs up, or thumbs down with a clause and a reason.
//
// App.jsx shows it under the table. Only fixed words can be picked, so no private text is sent.
import { useState } from "react";
import { sendVote } from "./check.js";
import { REASONS, clauseName } from "./words.js";

function Reason({ rows, onSend }) {
  const send = (event) => {
    event.preventDefault();
    const { clause, reason } = event.target.elements;
    onSend({ up: false, clause: clause.value, reason: reason.value });
  };
  return (
    <form onSubmit={send}>
      <label htmlFor="clause">Which clause?</label>
      <select id="clause" name="clause">
        <option value="">All or none of them</option>
        {rows.map((row) => (
          <option key={row.clause} value={row.clause}>
            {clauseName(row.clause)}
          </option>
        ))}
      </select>
      <label htmlFor="reason">What is wrong?</label>
      <select id="reason" name="reason">
        {REASONS.map((reason) => (
          <option key={reason}>{reason}</option>
        ))}
      </select>
      <button type="submit">Send</button>
    </form>
  );
}

export function Vote({ id, rows }) {
  const [step, setStep] = useState("ask");
  const send = async (vote) => setStep((await sendVote({ id, ...vote })) ? "sent" : "failed");
  return (
    <section>
      <h2>Was this result right?</h2>
      {step !== "sent" && (
        <p className="vote">
          <button type="button" onClick={() => send({ up: true })}>
            Yes, thumbs up
          </button>
          <button type="button" onClick={() => setStep("why")}>
            No, thumbs down
          </button>
        </p>
      )}
      {step === "why" && <Reason rows={rows} onSend={send} />}
      <p role="status" className="small">
        {step === "sent" && "Thank you. We store only your choice, not your file."}
        {step === "failed" && "We could not store your answer. Please try again."}
      </p>
    </section>
  );
}
