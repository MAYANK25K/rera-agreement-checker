// Asks if a result or an answer was right: thumbs up, or thumbs down with a reason.
//
// Result.jsx shows it under the list, with the clauses to pick from, and Ask.jsx under an
// answer. Only fixed words can be picked, so no private text is sent.
import { useState } from "react";
import { sendVote } from "./check.js";
import { VOTES, clauseName } from "./words.js";

function Clause({ rows }) {
  return (
    <>
      <label htmlFor="clause">Which clause?</label>
      <select id="clause" name="clause">
        <option value="">All or none of them</option>
        {rows.map((row) => (
          <option key={row.clause} value={row.clause}>
            {clauseName(row.clause)}
          </option>
        ))}
      </select>
    </>
  );
}

function Reason({ about, rows, onSend }) {
  const send = (event) => {
    event.preventDefault();
    const { clause, reason } = event.target.elements;
    onSend({ up: false, clause: clause?.value, reason: reason.value });
  };
  return (
    <form onSubmit={send}>
      {rows && <Clause rows={rows} />}
      <label htmlFor={`${about}-reason`}>What is wrong?</label>
      <select id={`${about}-reason`} name="reason">
        {VOTES[about].reasons.map((reason) => (
          <option key={reason}>{reason}</option>
        ))}
      </select>
      <button className="small" type="submit">Send</button>
    </form>
  );
}

export function Vote({ id, about, rows }) {
  const [step, setStep] = useState("ask");
  const send = async (vote) => setStep((await sendVote({ id, ...vote })) ? "sent" : "failed");
  // An answer stands under the heading of its own part of the page.
  const Title = rows ? "h2" : "h3";
  return (
    <section className="vote">
      <Title>{VOTES[about].title}</Title>
      {step !== "sent" && (
        <p>
          <button className="small" type="button" onClick={() => send({ up: true })}>
            Yes, thumbs up
          </button>
          <button className="small" type="button" onClick={() => setStep("why")}>
            No, thumbs down
          </button>
        </p>
      )}
      {step === "why" && <Reason about={about} rows={rows} onSend={send} />}
      <p role="status" className="soft">
        {step === "sent" && VOTES[about].thanks}
        {step === "failed" && "We could not store your answer. Please try again."}
      </p>
    </section>
  );
}
