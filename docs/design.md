# Design

Pictures of how the parts fit. Each one is updated when the code changes. The project was built in phases 0 to 12, and
"since phase 9" says when a part came. Pictures of the page itself are in [guide.md](guide.md).

## The big picture

```mermaid
flowchart LR
    U[Web page<br>web/] --> A[Web API<br>app/main.py]
    A -->|PDF| C[Agreement check by code<br>app/check.py]
    A -->|question| Q[Answer path<br>app/ask.py]
    C -.->|not sure| M[Answer model<br>on this computer]
    Q --> D[(PostgreSQL:<br>official rules)]
    Q --> K[Embedding model<br>and reranker]
    Q --> M
```

This is the app on your own computer. The check works with code alone. Questions need the database and all three models.
Nothing leaves the computer. The online page has no server at all; see "The online page" at the end.

## How we test and improve

```mermaid
flowchart LR
    F[Real failure] --> W[Cause, found<br>by reading]
    W --> R[Rule to keep it,<br>written first]
    R --> C[One change]
    C --> S[Score on the<br>same cases]
    S --> G{Rule met?}
    G -->|yes| K[Keep]
    G -->|no| X[Remove]
    K --> L[docs/fixes.md]
    X --> L
    L --> F
```

What each idea scored is in `docs/ideas.md`.

## How a document gets in

```mermaid
flowchart LR
    A[Official PDF<br>data/sources.csv] --> B[Page text<br>data/get_docs.py]
    T[Scans: text written down from<br>the page images, data/typed] --> B
    B --> C[Clean: drop page headers<br>app/read_pdf.py]
    C --> D[Cut at clause numbers<br>app/cut.py]
    D --> E[(PostgreSQL<br>app/db.py)]
    U[New official PDF] -.-> R[Docling reads it,<br>poor pages: please check]
    R -.-> C
```

The official documents keep their checked page text, because every label quote is tested against it.
For the scans, a language model wrote that text down from the page images. Docling was chosen for new official PDFs
that have no checked text yet (dotted: not used by the app so far). An uploaded agreement is read by pypdfium2 in
memory and never stored; see "How an agreement is read" and "How an agreement is checked" below. When the text of a document changes, its hash changes,
and `app/db.py` deletes the old pieces and writes the new ones in one step.

## The database tables

```mermaid
erDiagram
    documents ||--o{ pieces : "has"
    documents {
        text id
        text title
        date date
        text version
        text hash
    }
    pieces {
        bigint id
        text doc
        text clause
        int page
        int last_page
        date date
        text version
        text hash
        text text
        vector embedding
    }
```

`version` is the name of the cut and `hash` the SHA-256 of the page text. Both are copied onto each piece, so a found
piece says by itself which text and which cut it came from. Deleting a document deletes its pieces.
`embedding` is the vector of the piece (1024 numbers). The `text` column also has a BM25 index. A piece that was
just stored has no vector until `embed_missing` runs.

## How a question finds its pieces

```mermaid
flowchart LR
    Q[Question] --> V[Vector of the question<br>Ollama]
    V --> M[Meaning search<br>cosine in pgvector]
    Q --> W[Word search<br>BM25 in pg_search]
    M --> G{Best cosine<br>below the limit?}
    G -->|yes| N[I did not find this]
    G -->|no| P[Best pieces up to<br>1,500 tokens]
    W -.-> J[Join by place<br>join_lists]
    M -.-> J
    P --> A[Answer<br>app/answer.py]
```

The solid path is what starting point C runs. The dotted path is the join of the two lists. It is measured, but it
is not on the default path, because it did not beat meaning search alone (`docs/decisions.md`, phase 4).
Word search stays as a tool for the tests. The limit for "not found" in this picture was removed in phase 5, as the next
part shows.

## How the pieces reach the model (since phase 5)

```mermaid
flowchart LR
    Q[Question] --> M[Meaning search<br>50 pieces]
    M --> R[Reranker<br>app/rerank.py]
    R --> E[First 8 pieces]
    E --> A[Prompt and answer<br>app/answer.py]
    E -.-> O[Old-rule step<br>app/replaced.py]
    C[data/replaced.csv] -.-> O
    O -.-> T[Phase 6 test only<br>evals/run_e.py]
```

Phase 5 removed the limit for "not found" and added the reranker. The solid path is the default. The dotted path is
the old-rule step of phase 6. It reads `data/replaced.csv` while the prompt is built: replaced words with their new
words on record are swapped for `[replaced from DAY by SOURCE: "new words"]`, and wrong and outranked words get a NOTE
line above the piece. It lost on the judged answers (fixes 29 and 30), so only `evals/run_e.py` uses it, to repeat
the test. The pieces in the database never change. None of the seven ways to change the question is on either path
(`docs/fixes.md`, fix 28).

## How an answer is proven (since phase 7)

```mermaid
flowchart TD
    Q[Question] --> S[Search: meaning 50,<br>reranker keeps 8<br>app/ask.py]
    S --> A[Free answer<br>prompt answer-1]
    A -->|not found| F[I did not find this]
    A --> P[Proof form: quotes<br>with clause numbers<br>prompt proof-1]
    P --> N[Code puts each quote under<br>a clause that holds its words]
    N --> C{Every quote word for word<br>in its clause, and in the answer?<br>app/quotes.py}
    C -->|yes| OUT[Answer with each quote,<br>its document and page]
    C -->|no, first time| AG[List of faults,<br>one more try<br>prompt quote-again-2]
    AG --> N
    C -->|no, second time| NS[I am not sure]
    P -.->|clauses do not fit,<br>at most two times| W[Better search words<br>prompt search-again-1]
    W -.-> S
```

`app/ask.py` is the one door: the question page calls `ask(question, conn)`. The dotted
path is the second search; the constant `SEARCH_AGAIN` in `app/ask.py` says whether the default takes it (fix 37). The
old and the new clauses of a second search take turns, and still 8 go to the model.
Since phase 10 the second search also stops when the model repeats a line or the question itself, or writes a line
without a letter or number (fix 54). None of the extras of phase 10 is on this path, and the app does not use
`app/cache.py`.

## How a score is guarded (since phase 8)

```mermaid
flowchart LR
    PR[Pull request] --> T[Tests and style]
    T --> G{Score gate<br>evals/gate.py}
    G -->|prompts or answer-path<br>files changed| X[Fail: answers are stale]
    G -->|judge kappa below 0.379| X2[Fail: judge not trusted]
    G -->|candidate worse than<br>baseline, more than luck| X3[Fail: worse answers]
    G -->|none of these| OK[Pass]
```

The same GitHub check also looks for secrets in every commit, checks the made agreements again by code
(`evals/agreement_gate.py`), builds the online page and runs its tests with Node. It does not build the page of the app
or the Docker image.
The gate has no model, so it reads the saved answer files named in `evals/gate.json`. A change to a file on the
answer path (16 files: the app code, its prompts and `data/replaced.csv`) means the saved answers no longer belong to
the code: run the answers and the judge again, then `python -m evals.gate fingerprint`. A new phase that wins names
its answer file as the candidate; the old winner stays the baseline until the pull request is merged.

## How an agreement is checked (since phase 9)

```mermaid
flowchart LR
    P[Page texts: all text and seen text,<br>app/read_agreement.py] --> S[Join broken words, clean, cut at<br>clause numbers, sentences]
    S --> C[Each protected clause, for<br>both texts: app/check.py]
    C --> N[Numbers, start, who acts,<br>doubt words: compare_clause.py]
    C --> L[Lists: force majeure,<br>amenities: compare_lists.py]
    N --> H[Hidden or cancelled?<br>Then not sure]
    L --> H
    H --> R{not sure?}
    R -->|yes, and the measured<br>model runs| M[Model may prove a change<br>with a real quote: read_clause.py]
    R -->|no| W[Unread words or an empty page:<br>doubt the clause or name the page]
    M --> W
    W --> O[Result with both quotes<br>and pages]
    Q[Question: POST /ask] --> A[app/ask.py, the answer<br>path of phase 7]
```

Code decides first. The model sees only what code is not sure about, and code checks its quote word for word; its
"matches" changes nothing. It never gets a clause that is hidden or cancelled by its number, and after 120 seconds the
result of code counts. A page without text turns "missing" into "not sure" and is named next to a "matches". A page
with words that we could not read turns "matches" into "not sure", but not for the list of amenities.
The answer says "Checked by" with the model and prompt, or "code only". The question page calls the same `ask()`
of phase 7. Since phase 10 that path also stops at a repeated search line, so its answers are scored again (fix 54).

## How an agreement is read (since phase 11)

```mermaid
flowchart LR
    B[PDF in the request body] --> U[Size, first bytes, checks per minute<br>app/upload.py]
    U -->|refused| X[400, 413, 415 or 429<br>with a clear message]
    U --> F[Own process with a time limit<br>app/check_file.py]
    F --> N[Notes and form fields<br>drawn into the page]
    N --> D[Draw the page<br>app/hidden_text.py]
    D --> A[All text]
    D --> S[Seen text: letters that<br>show on the drawing]
    D --> W[Wipe the letters that we read.<br>A line of words left?<br>app/unread_words.py]
    A --> C[app/check.py]
    S --> C
    W --> C
```

The text inside a PDF does not say what a person sees, so the drawing decides. The clauses are checked with all text and
with the seen text, and hidden words can make a result worse, never better. The PDF and its texts are only in memory.
If every page is empty for a person, the user hears that the file may be a scan (422). One way around this is known: a
false letter table, where the drawn "1" is a "5" in the text.

## What stays after a check or a question (since phase 11)

```mermaid
flowchart LR
    R[Request] --> I[One id, 8 signs]
    I --> AN[Answer and its header]
    I --> L[Log: one line with sizes,<br>result and seconds]
    I --> T[Trace: one line for each step<br>app/trace.py]
    L --> H[Hide private details<br>app/hide.py]
    T --> H
    AN --> V[Vote with this id<br>app/feedback.py]
    V --> C[(feedback.csv)]
    C --> K[A person checks each thumbs down<br>evals/check_feedback.py]
    K -->|real| E[New test case]
```

Only log lines and votes stay. A vote has fixed words, so no text of a person can get in, and it needs the id of a
check or an answer that this app finished. The question is not stored, so a thumbs down for an answer does not say which
question it was.

## What runs in Docker (since phase 11)

```mermaid
flowchart LR
    U[Browser] --> A[app]
    A --> D[(db)]
    R[rules: stores the rules<br>once, then ends] --> D
    A --> H[On the computer itself:<br>answer model 8080, reranker 8081,<br>Ollama 11434]
    R --> H
```

The app and the step `rules` reach the models at `host.docker.internal`. The check works without the database and the
models; questions need all of them.

## The online page

```mermaid
flowchart LR
    V[The visitor's PDF] --> I[main.js] --> K[worker.js:<br>Python in the browser]
    K --> C[The same check as the app<br>app/check.py]
    C --> M[Where is each clause, and<br>which words decide?<br>app/marks.py]
    M --> T[result.js]
    T --> L[The list<br>list.js, plain.js]
    T --> D[The marked pages<br>desk.js]
    D -->|draw page 7| K
    T --> W[The message<br>mail.js]
```

The PDF never leaves the browser. The check runs in a worker, so the page stays alive and the visitor can stop it.
`app/marks.py` finds the clause on its page again and gives its place in hundredths of the page, so the marker fits at
every size. It only points, and never changes a result. A page is drawn when it comes near the screen and thrown away
when it is far, because a long agreement would fill the memory. `plain.js` turns a reason of the code into an easy
sentence, and when the amounts do not fit together it only repeats what the agreement says.

The app shows the same result screen. `web/src/Result.jsx` is the frame, and the files in `web/demo/` fill it. Two parts
are different. The server finds the places (`app/mark_file.py`, in its own process, after the model), and pdf.js draws
the pages in the browser (`web/src/draw.js`), because the server keeps no file.

```mermaid
flowchart LR
    A[Made agreements,<br>saved answers and scores] --> P[evals/demo_page.py] --> J[data.json] --> H[how-good.html]
    B[app/ and data/ as a zip,<br>Pyodide and pypdfium2] --> E[evals/demo_checker.py] --> F[web/dist-demo]
    P --> F --> G[GitHub Pages]
```

Questions need the models and the database, so they work only in the app. The second page shows recorded results and
says so.
