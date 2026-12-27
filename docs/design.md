# Design

Pictures of how the parts fit. Each one is updated when the code changes. More pictures come with the phases that build their parts.

## How a document gets in

```mermaid
flowchart LR
    A[Official PDF<br>data/sources.csv] --> B[Page text<br>data/get_docs.py]
    T[Scans typed by hand<br>data/typed] --> B
    B --> C[Clean: drop page headers<br>app/read_pdf.py]
    C --> D[Cut at clause numbers<br>app/cut.py]
    D --> E[(PostgreSQL<br>app/db.py)]
    U[New PDF or upload] --> R[Docling reads it,<br>poor pages: please check]
    R --> C
```

The official documents keep their checked page text, because every label quote is tested against it.
Docling reads only PDFs that have no checked text yet. When the text of a document changes, its hash changes,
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
Word search stays as a tool, and phase 6 tests a router that sends a question naming a paper to it.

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
