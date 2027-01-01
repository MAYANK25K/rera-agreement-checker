// The table with the main scores. Each score stands next to its weak spot, also on a phone.
//
// Demo.jsx shows it. evals/demo_scores.py reads every number from the saved results.
export function Scores({ scores, run }) {
  return (
    <>
      <h2>Scores and their weak spots</h2>
      <p className="small">
        The agreement scores were recorded on {run.date} with code version {run.commit}. Checked by:
        code and {run.model}
      </p>
      <table>
        <caption>Each score is counted on our own test cases: right results out of all.</caption>
        <thead>
          <tr>
            <th scope="col">Test</th>
            <th scope="col">Score</th>
            <th scope="col">Weak spot</th>
          </tr>
        </thead>
        <tbody>
          {scores.map((row) => (
            <tr key={row.name}>
              <th scope="row">{row.name}</th>
              <td>{row.score}</td>
              <td>{row.weak}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </>
  );
}
