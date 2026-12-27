// The table with the recorded questions, and the answer beside its quotes when a row is opened.
//
// Demo.jsx shows it. The row that opens, its colours and the two columns come from web/src/.
import { Row } from "../src/Results.jsx";

// The model marks bold words with two stars, so every second part is bold.
function Answer({ text }) {
  return (
    <p className="as-written">
      {text.split("**").map((part, n) => (n % 2 ? <strong key={n}>{part}</strong> : part))}
    </p>
  );
}

function Quote({ quote }) {
  return (
    <>
      <blockquote>{quote.quote}</blockquote>
      <p>
        [{quote.number}] Source:{" "}
        <a href={quote.doc_link} target="_blank" rel="noreferrer">
          {quote.doc_title}
        </a>
        , page {quote.page}
      </p>
    </>
  );
}

function AnswerAndQuotes({ question }) {
  return (
    <>
      <p>{question.reason}</p>
      <p>What the answer key asks for: {question.facts}</p>
      <div className="both">
        <section>
          <h3>The answer</h3>
          <Answer text={question.answer} />
        </section>
        <section>
          <h3>The quotes</h3>
          {question.quotes.map((quote, n) => (
            <Quote key={n} quote={quote} />
          ))}
          {question.quotes.length === 0 && <p>No quotes, because there is no answer.</p>}
        </section>
      </div>
    </>
  );
}

function QuestionTable({ questions }) {
  return (
    <table>
      <caption>Click a question to see the answer and its quotes side by side.</caption>
      <thead>
        <tr>
          <th scope="col">Question</th>
          <th scope="col">Result</th>
          <th scope="col" className="reason">
            Why
          </th>
        </tr>
      </thead>
      <tbody>
        {questions.map((q) => (
          <Row key={q.id} name={q.question} label={q.label} word={q.word} reason={q.reason}>
            <AnswerAndQuotes question={q} />
          </Row>
        ))}
      </tbody>
    </table>
  );
}

export function Questions({ questions, run }) {
  return (
    <>
      <h2>Recorded questions about the rules</h2>
      <p>
        The project also answers questions from the official documents. {run.rule} A second model
        marked each answer against the answer key, and it can be wrong too.
      </p>
      <p className="small">
        Recorded on {run.date} with code version {run.commit}. Answered by: {run.model}. Marked by:{" "}
        {run.judge}
      </p>
      <QuestionTable questions={questions} />
    </>
  );
}
