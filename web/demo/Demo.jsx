// The whole demo page: saved agreement checks, saved questions and the scores, all recorded.
//
// main.jsx shows it. data.json is made by evals/demo_page.py, so no result is typed here. The
// table of clauses, its words and its colours are the ones of the real page in web/src/.
import { Legend, Results } from "../src/Results.jsx";
import { WARNING, clauseName, countLabels, labelWord } from "../src/words.js";
import data from "./data.json";
import { Questions } from "./Questions.jsx";
import { Scores } from "./Scores.jsx";

const CODE = "https://github.com/MAYANK25K/rera-agreement-checker";

function Intro() {
  return (
    <>
      <h1>Check your flat agreement: recorded examples</h1>
      <p>
        For flat buyers in Maharashtra. The real tool compares eight clauses that protect you with
        the RERA rules. It runs on a laptop and not on this page.
      </p>
      <p className="warning">
        These are recorded results, so you cannot check your own file here. {WARNING}
      </p>
    </>
  );
}

function Differences({ rows }) {
  const wrong = rows.filter((row) => row.label !== row.expected);
  return (
    wrong.length > 0 && (
      <>
        <p>Here the tool did not give the result of the answer key:</p>
        <ul>
          {wrong.map((row) => (
            <li key={row.clause}>
              {clauseName(row.clause)}: the tool says {labelWord(row.label)}, the answer key says{" "}
              {labelWord(row.expected)}.
            </li>
          ))}
        </ul>
      </>
    )
  );
}

function Agreement({ agreement: { name, right, rows } }) {
  return (
    <>
      <h2>Recorded check: agreement {name}</h2>
      <p className="count">{countLabels(rows)}</p>
      <p>Same result as the answer key: {right}</p>
      <Differences rows={rows} />
      <Results rows={rows} />
    </>
  );
}

function Agreements({ agreements, run }) {
  return (
    <>
      <h2>How we picked the agreements</h2>
      <p>
        We made these agreements ourselves from the official model form, and changed some clauses.
        No builder wrote them. {run.rule}
      </p>
      <p className="small">
        Recorded on {run.date} with code version {run.commit}. Checked by: code only
      </p>
      {agreements.map((agreement) => (
        <Agreement key={agreement.name} agreement={agreement} />
      ))}
    </>
  );
}

export function Demo() {
  return (
    <main>
      <Intro />
      <h2>What the four results mean</h2>
      <Legend />
      <Agreements agreements={data.agreements} run={data.check_run} />
      <Questions questions={data.questions} run={data.answer_run} />
      <Scores scores={data.scores} run={data.score_run} />
      <p>
        The code and all test results are <a href={CODE}>on GitHub</a>.
      </p>
      <p className="warning">{WARNING}</p>
    </main>
  );
}
