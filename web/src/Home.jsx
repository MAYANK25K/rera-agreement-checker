// The first screen: choose the agreement, wait, and what the check can and cannot do.
//
// App.jsx shows it and does the check. Its look comes from web/demo/home.css.
import { useEffect, useState } from "react";
import { CHECKING, CLAUSES, MOST_BYTES } from "./words.js";

function Choose({ onCheck }) {
  return (
    <div>
      <input
        className="unseen"
        id="file"
        type="file"
        accept="application/pdf,.pdf"
        aria-describedby="private"
        onChange={(event) => event.target.files[0] && onCheck(event.target.files[0])}
      />
      <label className="go" htmlFor="file">
        Choose your agreement (PDF)
      </label>
      <p>or drop the file here, up to {MOST_BYTES / 1024 ** 2} MB</p>
      <p id="private">
        <strong>Your file is not saved.</strong> This computer checks it, and the page forgets it
        when you close it.
      </p>
    </div>
  );
}

const Working = ({ onStop }) => (
  <div>
    <p id="step">Reading your agreement</p>
    <div className="turning" aria-hidden="true">
      <i />
      <i />
      <i />
    </div>
    <p>{CHECKING}</p>
    <button className="small" type="button" id="stop" autoFocus onClick={onStop}>
      Stop
    </button>
  </div>
);

// The whole window takes the file, because a PDF dropped beside the box would replace the page.
function useDrop(onDrop) {
  const [over, setOver] = useState(false);
  useEffect(() => {
    const act = (yes, drop) => (event) => {
      event.preventDefault();
      setOver(yes);
      if (drop && event.dataTransfer.files[0]) onDrop(event.dataTransfer.files[0]);
    };
    const acts = { dragover: act(true), dragleave: act(false), drop: act(false, true) };
    for (const [name, does] of Object.entries(acts)) addEventListener(name, does);
    return () => {
      for (const [name, does] of Object.entries(acts)) removeEventListener(name, does);
    };
  }, [onDrop]);
  return over;
}

export function Start({ busy, error, onCheck, onStop }) {
  const over = useDrop(busy ? () => {} : onCheck);
  return (
    <section className="hero wide">
      <div>
        <h1>What did the builder change in your flat agreement?</h1>
        <p className="lead">
          Add the PDF. You see which of the eight clauses that protect flat buyers in Maharashtra
          differ from the MahaRERA rules. You can also <a href="#ask">ask about the rules</a>.
        </p>
      </div>
      <div className={over ? "sheet over" : "sheet"}>
        {busy ? <Working onStop={onStop} /> : <Choose onCheck={onCheck} />}
        {/* The empty boxes stay, so a screen reader reads each new text. */}
        <p role="status" className="unseen">
          {busy && CHECKING}
        </p>
        <div role="alert">{error && <p className="miss">{error}</p>}</div>
      </div>
    </section>
  );
}

export const Limits = () => (
  <section className="band">
    <div className="wide limits">
      <div>
        <h2>The eight clauses</h2>
        <ul>
          {Object.values(CLAUSES).map((name) => (
            <li key={name}>{name}</li>
          ))}
        </ul>
      </div>
      <div>
        <h2>What it cannot do</h2>
        <p>It checks only these eight clauses. Everything else you must read yourself.</p>
        <p>It cannot read a scan, a photo or an agreement in Marathi.</p>
        <p>It can be wrong, both about a clause and in an answer.</p>
      </div>
    </div>
  </section>
);
