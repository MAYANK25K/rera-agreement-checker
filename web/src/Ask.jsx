// The second part of the page: a question about the rules, the answer, and the quotes that prove it.
//
// App.jsx shows it under the check of an agreement. ask.js talks to the web API. React puts all
// text in as text, so nothing from a question or an answer can run as a part of the page.
import { useState } from "react";
import { askQuestion, boldParts } from "./ask.js";
import { Vote } from "./Vote.jsx";
import { ASKING, MOST_LETTERS, WARNING, labelWord } from "./words.js";

const Source = ({ number, title, link, page }) => (
  <p className="source">
    {number ? `[${number}] ` : "Source: "}
    <a href={link} target="_blank" rel="noreferrer">
      {title}
    </a>
    , page {page}
  </p>
);

function Question({ busy, onAsk }) {
  const send = (event) => {
    event.preventDefault();
    if (!busy) onAsk(event.target.elements.question.value);
  };
  return (
    <form className="question" onSubmit={send}>
      <label htmlFor="question">
        Your question, in English or Hinglish (up to {MOST_LETTERS} letters)
      </label>
      <textarea id="question" name="question" rows="3" maxLength={MOST_LETTERS} required />
      {/* Not "disabled": that would take the keyboard focus away during the search. */}
      <button className="go" type="submit" aria-disabled={busy}>
        {busy ? "Looking..." : "Ask the question"}
      </button>
      <p className="soft">Your question is not saved. Please leave out names and flat numbers.</p>
    </form>
  );
}

function Quotes({ quotes }) {
  return (
    <>
      <h3>The exact words in the official documents</h3>
      {quotes.map((row, place) => (
        <div key={place}>
          <blockquote>
            [{row.number}] {row.quote}
          </blockquote>
          <Source title={row.doc_title} link={row.doc_link} page={row.pages} />
        </div>
      ))}
    </>
  );
}

function AlsoNamed({ rows }) {
  return (
    <>
      <h3>Also named in the answer, but without a quote</h3>
      {rows.map((row) => (
        <Source
          key={row.number}
          number={row.number}
          title={row.doc_title}
          link={row.doc_link}
          page={row.pages}
        />
      ))}
    </>
  );
}

function Answer({ question, reply }) {
  return (
    <div className="reply">
      <p className="soft">Your question: {question}</p>
      <p className="answer">
        {boldParts(reply.answer).map((part, n) => (n % 2 ? <strong key={n}>{part}</strong> : part))}
      </p>
      {reply.quotes.length > 0 && <Quotes quotes={reply.quotes} />}
      {reply.also_named.length > 0 && <AlsoNamed rows={reply.also_named} />}
      <p>
        <strong>{WARNING}</strong>
      </p>
      <p className="soft">Answered by: {reply.answered_by}</p>
      <Vote key={reply.id} id={reply.id} about="answer" />
    </div>
  );
}

// The empty status and alert boxes stay on the page, so a screen reader reads each new text.
function Outcome({ busy, error, done }) {
  return (
    <>
      <div role="alert">{error && <p className="miss">{error}</p>}</div>
      <p role="status" className="status">
        {busy ? ASKING : done && labelWord(done.reply.status)}
      </p>
      {done && <Answer question={done.question} reply={done.reply} />}
    </>
  );
}

export function Ask() {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [done, setDone] = useState(null);

  async function start(question) {
    setBusy(true);
    setError("");
    setDone(null);
    try {
      setDone({ question, reply: await askQuestion(question) });
    } catch (problem) {
      setError(problem.message);
    }
    setBusy(false);
  }

  return (
    <section id="ask" className="plain wide">
      <h2>Ask a question about the rules</h2>
      <p className="lead">
        The answer comes with the exact words of the official documents, or it says "I did not find
        this". It needs the language model on this computer.
      </p>
      <Question busy={busy} onAsk={start} />
      <Outcome busy={busy} error={error} done={done} />
    </section>
  );
}
