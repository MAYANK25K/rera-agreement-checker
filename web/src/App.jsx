// The whole page: choose a PDF, see the result beside the agreement, or ask about the rules.
//
// main.jsx shows it. check.js talks to the web API, Home.jsx is the first screen, Result.jsx the
// result and Ask.jsx the part for questions.
import { useEffect, useRef, useState } from "react";
import { Ask } from "./Ask.jsx";
import { checkFile } from "./check.js";
import { openPdf } from "./draw.js";
import { Limits, Start } from "./Home.jsx";
import { Result } from "./Result.jsx";
import { WARNING } from "./words.js";

const Top = () => (
  <header className="top wide">
    <span className="name">RERA Agreement Checker</span>
    <nav aria-label="Pages">
      <a href="#ask">Ask a question</a>
      <a href="https://github.com/MAYANK25K/rera-agreement-checker">Code</a>
    </nav>
  </header>
);

const Foot = () => (
  <footer className="foot-page wide">
    <p>
      <strong>{WARNING}</strong>
    </p>
    <p>Made by an independent developer. Not a service of MahaRERA.</p>
  </footer>
);

function useCheck() {
  const [now, setNow] = useState({ state: "start", error: "", done: null });
  const turn = useRef(0); // a stopped check must not show its result later

  async function check(file) {
    const mine = ++turn.current;
    setNow({ state: "working", error: "", done: null });
    try {
      const [answer] = await Promise.all([checkFile(file), openPdf(file)]);
      const { clauses: rows, checked_by: checkedBy, unread = [], ...rest } = answer;
      const done = { ...rest, name: file.name, rows, checkedBy, unread };
      if (mine === turn.current) setNow({ state: "result", error: "", done });
    } catch (problem) {
      if (mine === turn.current) setNow({ state: "start", error: problem.message, done: null });
    }
  }
  function startAgain() {
    turn.current++;
    setNow({ state: "start", error: "", done: null });
  }
  return { ...now, check, startAgain };
}

export function App() {
  const { state, error, done, check, startAgain } = useCheck();
  const first = useRef(true);
  useEffect(() => {
    document.body.dataset.state = state;
    if (state === "start" && !first.current) document.getElementById("file").focus();
    first.current = false;
  }, [state]);

  return (
    <>
      <div hidden={state === "result"}>
        <Top />
        <main>
          <Start busy={state === "working"} error={error} onCheck={check} onStop={startAgain} />
          <Limits />
          <Ask />
        </main>
        <Foot />
      </div>
      <Result done={done} onAgain={startAgain} />
    </>
  );
}
