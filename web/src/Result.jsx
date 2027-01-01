// The result beside the agreement: the frame for the result screen of the online page.
//
// App.jsx shows it. The files in web/demo/ fill the empty boxes by their ids, so both pages look
// and work the same. React leaves those boxes alone, because for React they are always empty.
import { useEffect } from "react";
import { downloadReport } from "./report.js";
import { Vote } from "./Vote.jsx";
import { WARNING } from "./words.js";

// These files look for the boxes when they load, so they may load only after the first drawing.
let screen = null;
async function loadScreen() {
  const [result, mail] = await Promise.all([import("../demo/result.js"), import("../demo/mail.js")]);
  result.setUpResult();
  mail.setUpMail();
  return result;
}

function Answer({ done, onAgain }) {
  return (
    <main id="side" hidden={!done}>
      <header>
        <span>{done?.name}</span>
        <button className="link" type="button" id="again" onClick={onAgain}>
          Check another
        </button>
      </header>
      <h1 id="title" tabIndex={-1} />
      <div id="list" />
      {done && (
        <div className="after">
          <p className="soft">Checked by: {done.checkedBy}</p>
          <Vote key={done.id} id={done.id} about="check" rows={done.rows} />
        </div>
      )}
      <footer>
        <button className="go" type="button" id="write">
          Write to the builder
        </button>
        <p className="ends">
          <span>{WARNING}</span>
          <button className="link" type="button" onClick={() => downloadReport(done)}>
            Download report
          </button>
        </p>
      </footer>
    </main>
  );
}

const Agreement = ({ shown }) => (
  <section id="agreement" aria-label="Your agreement" hidden={!shown}>
    <div id="desk" tabIndex={0} role="group" aria-label="The pages of your agreement">
      <div id="pages" />
    </div>
    <div id="rail" aria-hidden="true" />
    <div id="slip" hidden />
    <button className="go" type="button" id="back">
      Back to the list
    </button>
  </section>
);

const Mail = () => (
  <dialog id="mail" aria-labelledby="mail-title">
    <h2 id="mail-title">Message to the builder</h2>
    <p>Change anything you like. Nothing is sent from here.</p>
    <textarea id="text" aria-labelledby="mail-title" />
    <div>
      <button className="go" type="button" id="copy">
        Copy the message
      </button>
      <button className="link" type="button" id="close">
        Close
      </button>
    </div>
  </dialog>
);

export function Result({ done, onAgain }) {
  useEffect(() => {
    screen ??= loadScreen();
    if (!done) return;
    screen.then(({ showResult }) => {
      showResult({ clauses: done.rows, unread: done.unread, sizes: done.sizes, marks: done.marks });
      scrollTo(0, 0);
      document.getElementById("title").focus({ preventScroll: true });
    });
  }, [done]);
  return (
    <>
      <Answer done={done} onAgain={onAgain} />
      <Agreement shown={Boolean(done)} />
      <Mail />
    </>
  );
}
