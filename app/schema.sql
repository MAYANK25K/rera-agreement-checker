-- All tables. app/db.py runs this file at start; every line can run twice without harm.

-- One row per official document, with the hash of its page text and the cut that made its pieces.
CREATE TABLE IF NOT EXISTS documents (
    id      text PRIMARY KEY,
    title   text NOT NULL,
    date    date,
    version text NOT NULL,
    hash    text NOT NULL
);

-- One row per piece. Date, version and hash are copied from the document, so a search result
-- says by itself how old it is and which text and cut it came from.
CREATE TABLE IF NOT EXISTS pieces (
    id        bigserial PRIMARY KEY,
    doc       text NOT NULL REFERENCES documents (id) ON DELETE CASCADE,
    clause    text NOT NULL,
    page      integer NOT NULL,
    last_page integer NOT NULL,
    date      date,
    version   text NOT NULL,
    hash      text NOT NULL,
    text      text NOT NULL
);

CREATE INDEX IF NOT EXISTS pieces_doc ON pieces (doc);

-- Phase 4. The vector of a piece (1024 numbers from qwen3-embedding:0.6b) is written by
-- app/db.py, embed_missing. It is added here with ALTER, so a database made in phase 3 gets it too.
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pg_search;
ALTER TABLE pieces ADD COLUMN IF NOT EXISTS embedding vector(1024);

-- BM25 over the words of each piece, with English stemming ("refunded" and "refund" match).
-- No index for the vectors: 743 pieces are searched exactly in under a millisecond (docs/fixes.md).
CREATE INDEX IF NOT EXISTS pieces_words ON pieces
    USING paradedb (id, (text::pdb.simple('stemmer=english')));
