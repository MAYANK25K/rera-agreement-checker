// The table with the eight clauses, and the two texts side by side when a row is opened.
//
// App.jsx shows it after a check, and web/demo/ shows saved results with it. Ask.jsx uses Badge
// and Source for an answer. React puts all text in as text, so nothing from the PDF can run as a
// part of the page.
import { Fragment, useState } from "react";
import { LABELS, NOT_FOUND, READ_ALL, clauseName, labelWord } from "./words.js";

export const Badge = ({ label, word = labelWord(label) }) => (
  <span className={`badge ${label.replace(" ", "-")}`}>{word}</span>
);

export const Source = ({ number, title, link, page }) => (
  <p>
    {number ? `[${number}]` : "Source:"}{" "}
    <a href={link} target="_blank" rel="noreferrer">
      {title}
    </a>
    , page {page}
  </p>
);

export function Legend() {
  return (
    <dl className="legend">
      {Object.entries(LABELS).map(([label, { means }]) => (
        <div key={label}>
          <dt>
            <Badge label={label} />
          </dt>
          <dd>{means}</dd>
        </div>
      ))}
    </dl>
  );
}

function BothTexts({ row }) {
  return (
    <>
      <p>{row.reason}</p>
      <div className="both">
        <section>
          <h3>Your agreement{row.page && `, page ${row.page}`}</h3>
          {row.quote ? <blockquote>{row.quote}</blockquote> : <p>{NOT_FOUND}</p>}
        </section>
        <section>
          <h3>The rule</h3>
          <p>{row.rule}</p>
          <blockquote>{row.rule_quote}</blockquote>
          <Source title={row.doc_title} link={row.doc_link} page={row.rule_page} />
        </section>
      </div>
    </>
  );
}

export function Row({ name, label, word, reason, children }) {
  const [open, setOpen] = useState(false);
  // The click handler is on the whole row. The button inside makes it work with the keyboard.
  return (
    <Fragment>
      <tr className="clause" onClick={() => setOpen(!open)}>
        <th scope="row">
          <button type="button" aria-expanded={open}>
            {name}
          </button>
        </th>
        <td>
          <Badge label={label} word={word} />
        </td>
        <td className="reason">{reason}</td>
      </tr>
      {open && (
        <tr>
          <td colSpan={3} className="detail">
            {children}
          </td>
        </tr>
      )}
    </Fragment>
  );
}

export function Results({ rows }) {
  return (
    <>
      <p>A clause can say what the rules ask for. {READ_ALL}</p>
      <table>
        <caption>Click a clause to see your agreement and the rule side by side.</caption>
        <thead>
          <tr>
            <th scope="col">Clause</th>
            <th scope="col">Result</th>
            <th scope="col" className="reason">
              Why
            </th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <Row key={row.clause} name={clauseName(row.clause)} label={row.label} reason={row.reason}>
              <BothTexts row={row} />
            </Row>
          ))}
        </tbody>
      </table>
    </>
  );
}
