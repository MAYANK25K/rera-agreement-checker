# Decisions

Each choice has a reason, a date and a link. Newest phase at the end.

## Phase 0: tools (checked on 26 December 2026)

| Tool | Version | Why | Source |
|---|---|---|---|
| uv, Python 3.13 | `uv.lock` holds exact versions | One fast tool with a lock file | https://pypi.org/project/uv/ |
| ruff, pytest | 0.17.8, 9.2.0 | Style check and tests | https://pypi.org/project/ruff/ , https://pypi.org/project/pytest/ |
| llama.cpp | build b13718, CUDA 13.5 | Runs every candidate the same way and can keep part of a model in normal memory | https://github.com/ggml-org/llama.cpp/releases/tag/b13718 |
| PostgreSQL image | `paradedb/paradedb:0.28.4-pg18` | Has `vector` 0.8.7 and `pg_search` 0.28.4 in one database | https://hub.docker.com/r/paradedb/paradedb/tags |

## Phase 0: which local models

Laptop: RTX 4060 with 8 GB, 16 GB memory, Windows. PostgreSQL and Docker were running, and so were the
editor and a browser. Thinking was off for every model. Each model had 10 JSON cases, 10 tool cases
and 10 questions about Order 38/2022. The cases are in `evals/model_bench_cases.json`, the answers in `evals/results/`.

| Model | JSON | Tools | Questions | Of 30 | Tokens per second | Seconds to read 4,000 tokens, first / second run | Memory used, GB | Memory left, GB | Graphics memory in use, GB |
|---|---|---|---|---|---|---|---|---|---|
| qwen3.5-9b-q4 | 10 | 10 | 9 | 29 | 40.7 | 3.7 / 3.3 | 5.9 | 1.0 | 6.1 |
| gemma-4-12b-q4 | 10 | 10 | 9 | 29 | 13.4 | 8.8 / 8.4 | 7.7 | 0.3 | 6.9 |
| qwen3.5-4b-q4 | 9 | 10 | 9 | 28 | 51.8 | 2.6 / 2.3 | 3.6 | 2.9 | 3.8 |
| gemma-4-26b-q4 | 10 | 9 | 8 | 27 | 26.4 | 27.5 / 10.6 | 8.1 | 0.9 | 6.9 |
| qwen4-35b-q3 | 9 | 10 | 6 | 25 | 32.1 | 33.0 / 7.9 | 9.2 | 0.3 | 7.2 |
| gemma-4-e4b-q4 | 6 | 10 | 8 | 24 | 46.5 | 1.8 / 1.6 | 3.3 | 2.7 | 3.6 |

Graphics memory includes about 0.7 GB that Windows uses. "Memory used" counts the model file that Windows keeps
in memory for speed, and Windows can take a part of it back. So it shows pressure, not an exact need.

**Choice**

- **Main model: Qwen3.5 9B (4-bit).** It fits fully on the graphics card, is fast, and shares the best score.
- **Fast model: Qwen3.5 4B (4-bit).** It needs much less graphics memory and was only one case behind. It does not fit next to the main model, so only one of them runs at a time.
- **Judge: Gemma 4 12B (4-bit).** It comes from another maker than the main model and shares the best score. It is slow and fills the memory, but it runs alone and only during tests.

**Not chosen**

- Qwen4 35B (3-bit): it runs, but it needs the most memory, is slower to start, and had the lowest question score. We saw no gain that pays for this.
- Gemma 4 26B: slower than the main model, little memory left, and no better score.
- Gemma 4 E4B: it wrote wrong numbers in the JSON cases. Numbers are the heart of this project.
- Not tested: Muse Glimmer 1.5 30B, because all its weights work for every word and most of them do not fit on the card. Qwen3.6 35B, because its size is close to Qwen4 and the bigger models showed no gain here. Inkling 2 Mini, because its page recommends 32 GB of graphics memory.

**What this does not prove**

- 30 cases are too few to rank the top models. They can only rule a model out.
- The large models might do better with thinking on or with a 4-bit file. We did not test that. If the main model is too weak in a later phase, this is the first thing to try.
- Every model failed "Is a shortage of workers force majeure?". Five of six replied only NOT FOUND, although the definition in the Act is a closed list. The prompt may push them there. We come back to this when we build the answers.

Embedding and reranker models are tested on our own search questions in the search phases.

Model pages, all Apache 2.0: https://huggingface.co/unsloth/Qwen3.5-9B-GGUF , https://huggingface.co/unsloth/Qwen3.5-4B-GGUF ,
https://huggingface.co/unsloth/gemma-4-12B-it-qat-GGUF , https://huggingface.co/unsloth/gemma-4-26B-A4B-it-qat-GGUF ,
https://huggingface.co/unsloth/gemma-4-E4B-it-qat-GGUF , https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF

## Phase 1: documents and labels (checked on 26 December 2026)

**What we may use.** The copyright policy of MahaRERA allows free copies of its material if they are correct, not misleading,
and name the source: https://www.maharera.maharashtra.gov.in/copyright-policy . So the page text in `data/text/` is in the
repo, with MahaRERA named as the source. The PDFs are not: `data/get_docs.py` downloads them from the official links in
`data/sources.csv` and stops if a file has changed. The text of eleven scanned orders was written down from the page images by a language model, some only in part.

**Eight protected clauses.** Order 38/2022 names six. Order 54/2024 says the same about parking and Order 57/2024 about
amenities. The quotes are in `data/protected.csv`.

**Three months for the conveyance of a building in a layout.** Order 38/2022 page 5 prints "one month". The gazette of
6 June 2019 says three months, section 17 of the Act says three months, and Order 4/2017 says that section 17 wins.
We use three months. This is our reading and not legal advice.

**One small plot or few flats: no registration.** The website FAQ (answers 4 and 5) asks for registration when only one limit is
passed. Order 62/2024 page 3 says that 500 square meters or less, or eight flats or fewer, is enough alone. The order says the
same as section 3(2)(a) of the Act, so we follow it. `data/replaced.csv` lists such old texts, and no label may
rest on them. We found this only because a person rejected a label. Other orders on the official list may be missing too.

**The official model agreement is not enough.** The form in Order 60/2024 allows more reasons for delay than section 6, gives
no time limit for the society, and counts the conveyance from the registration of the society. An agreement with exactly this
wording gets "not sure" or "missing" for these clauses, because the builder used the official form.

**Agreements.**

| Kind | Open | Hidden | Label comes from |
|---|---|---|---|
| Model agreement with known changes | 9 | 3 | The same list that makes the change |
| Public blank agreements | 6 | 2 | Read clause by clause, with page and quote |

- We made our own changed files because then the key is exact. They are cleaner than real ones, so we also need the public ones.
- The project pages of MahaRERA need a browser and a script cannot fetch the files. We use copies on property websites of blank drafts.
  We keep only link and hash in `evals/agreements/public.csv`, because these files are not ours to publish. A link can disappear.
- **Where they come from and how we use them.** Each file has its link in the list. We quote single clauses with the page number, only to
  test if a checker finds changed clauses. We do not republish the files, and we say nothing about the builder. If an owner asks us to
  remove a link or a quote, we remove it: open an issue in this repo.
- We use only the clauses of these agreements. No code skips the other pages yet. To read a full file, open its link in `evals/agreements/public.csv`.
- Two of the first six files were removed again, because pages in them had a person's tax number and filled-in payments. `data/get_docs.py`
  now stops when an agreement has a person's tax number, an Aadhaar number or a mobile number. It cannot see names or payment slips, so
  somebody still has to read a new file in full. Our rule for "blank": no buyer names and no personal numbers.
- Both removed files were redevelopment projects, where a society exists already. So this kind is not in the open test set now.

**Ready-made labels from the web.** We looked for them and found nothing that answers our question: is this right under the
rules of Maharashtra, and which sentence proves it?

- https://huggingface.co/datasets/transitionGap/rera-india-prefered-dataset-prep-small : 280 rows with general answers. The rows we read have no official quote.
- https://huggingface.co/datasets/Exploration-Lab/IL-TUR : Indian court texts, other tasks, no commercial use.
- https://huggingface.co/datasets/theatticusproject/cuad : business contracts from the United States.

We do use one public source: deviation reports. A builder must list what its agreement changes in the model agreement
(Order 60/2024). These changes are real and not invented by us. The report says what was changed, not if it is allowed,
so each change still gets its own label. Links are in `evals/agreements/deviations.csv`.

**Tools, only for making and checking test data**

| Tool | Version | Why | Source |
|---|---|---|---|
| pypdfium2 | 5.16.0, BSD and Apache | Gives page text with page numbers. This is not the final PDF reader; phase 3 compares those | https://pypi.org/project/pypdfium2/ |
| fpdf2 | 2.9.0, LGPL | Writes the changed agreements as real PDF files | https://pypi.org/project/fpdf2/ |

**What this does not prove**

- A quote that exists can still prove only half of a label. Code cannot see this. In the check by hand this was the most common reason to reject a row
  (`evals/results/label_check.csv`). After it, all questions and all labels of real agreements were read again with a stricter rule.
- "Our documents do not settle it" can also mean that we do not have the right document. We use 17 papers, and the official list has many more.
- The hidden labels were made before the stricter rule, and nobody has read them again. Else they would not be hidden.
- A language model wrote down the text of the scanned pages from the images once, and the quoted numbers were compared with the images again, also by a model. No person has read them a second time, and the quote check cannot find a mistake in that text.

## Phase 2: two starting points (checked on 26 December 2026)

| Tool | Version | Why | Source |
|---|---|---|---|
| httpx | 0.29.0, the newest stable | Talks to both model servers; no model library needed | https://pypi.org/project/httpx/ |
| Ollama | 0.40.25 (0.40.26 of 24 December is the newest; a patch step, so we did not update in the middle of a phase) | Runs the embedding model next to llama.cpp | https://github.com/ollama/ollama/releases |
| llama.cpp | b13718, kept. The newest release on the page is called v1.2.0 (16 December) | Phase 2 needs nothing new from it, and a new build would make the phase 0 numbers less comparable | https://github.com/ggml-org/llama.cpp/releases |
| qwen3-embedding:0.6b | Q8_0, 1024 numbers per vector, 32,768 tokens, Apache 2.0 | Knows many languages and is small (639 MB), so it fits next to the main model | https://ollama.com/library/qwen3-embedding , https://huggingface.co/Qwen/Qwen3-Embedding-0.6B |

The model card says that a question needs a one-line task in front ("Instruct: ...\nQuery:..."), and a piece does not.
We follow it. `bge-m3` is the other candidate from the brief; phase 4 compares the two on our questions.

**Why A cannot hold everything.** Our 17 texts are 119,277 tokens, counted by the main model's own tokenizer. Its window on
this laptop is 32,768. The Act alone is 28,785 and the Rules of 2017 are 35,926. So A takes the smallest documents first until
the window is full, and leaves out texts that a newer one replaces as a whole (the 2019 FAQ, Order 35/2022). That gives 12
documents and 28,017 tokens. The Act, the Rules and the website FAQ stay out. We chose "smallest first" because it uses no
knowledge of the questions. "The Act only" is another fair choice; we did not measure it.

**Why B is this simple.** A new piece every 1,000 letters, never over a page end, no overlap, top 5 by cosine in plain Python.
It is the "old way" of the brief on purpose: phase 3 and 4 must show what each better step adds.

**When is a found piece right?** Same document and page as a label quote, and at least 30 letters in a row of that quote.
A cut can split a quote, so either half counts if it is long enough.

**When is a gap more than luck?** We resample the 110 questions 10,000 times with repeats (a bootstrap) and note the gap
in right answers on each draw. Each draw takes the same question for both sides (paired), so a question that is easy for
both does not widen the range. The seed is fixed, so the README number is the same on every run. If the middle 95 in 100
gaps include 0, we write "not proven". Our own 15 lines in `evals/metrics.py`, so no library is needed.

**Which failures we read.** 20 random failures of each starting point, with a fixed seed, so the sample is not only the
first group in the file. One cause each, saved in `evals/results/phase-2-failures.csv` and checked by script against
the saved data.

## Phase 3: reading and cutting (checked on 26 December 2026)

| Tool | Version | Why | Source |
|---|---|---|---|
| Docling | 2.159.2, MIT | Reads new PDFs and uploads, with a grade per page. In the package group `read`, so the GitHub check does not install PyTorch | https://pypi.org/project/docling/ , https://docling-project.github.io/docling/concepts/confidence_scores/ |
| onnxruntime | 1.32.0 | Runs Docling's text recognition (RapidOCR 3.10.1). Its PyTorch weights fail the safe loading of torch 2.6 and newer; we did not switch that safety off | https://docling-project.github.io/docling/concepts/OCR/ |
| Marker | 2.2.1, code Apache 2.0, weights under a modified OpenRAIL-M licence (free below 5 million USD revenue) | Compared only, in a temporary environment. Not a project package | https://pypi.org/project/marker-pdf/ , https://github.com/datalab-to/marker |
| pypdfium2 | 5.16.0 kept (5.16.1 came out today) | Still gives the checked text of the official documents | https://pypi.org/project/pypdfium2/ |
| psycopg | 3.3.11, LGPL | Talks to PostgreSQL | https://pypi.org/project/psycopg/ |
| PostgreSQL image | `paradedb/paradedb:0.28.4-pg18`, still the newest | One database for text, keywords and vectors | https://hub.docker.com/r/paradedb/paradedb/tags |

Ollama and llama.cpp were not changed in the middle of the project's measurements.

**Which reader.** Four readers read the same 10 pages on the processor (`evals/compare_readers.py`). The scores are in the
README and in `evals/results/phase-3-readers.json`; the text each reader gave is saved next to it. The choice was close,
so an independent judge (a fresh model run that did not get my opinion) scored five options: Docling for every page 9 of 10,
Marker 5, a mix of pypdfium2 and Docling 5, no reader and the text written down from the images only 2, Docling plus Marker for poor pages 4. We took the
only option at 9 or more. After that we saw that Marker puts the margin titles of the Act before their sections, and
Docling and pypdfium2 do not. The judge kept its scores: the Act has a text layer, and its own list of sections gives the titles
without any reader.

**Which pages are "please check".** Docling grades every page poor, fair, good or excellent. On our 10 pages only the
Marathi page had a mean grade of "fair" (its lowest grade was "poor"). So a mean grade of "fair" or "poor" marks a page
"please check". Ten pages are few for this limit. Phase 9 did not check it on agreements: uploads are still read by
pypdfium2, and a PDF without text is refused.

**The official documents keep their text.** For the scans, a language model wrote the text down from the page images, and Docling's word similarity to it was 0.944, not 1.0.
The text layers already pass every label quote. A new reader there would only break checked quotes, for example the
hyphen of "sub-section" that Docling drops at a line end.

**How we compare ways to cut.** Recall@5 counts right pieces, and the number of right pieces changes with the size of a
piece, so it cannot compare two ways to cut. We ask: does every label quote stand whole in the text that the model gets,
when every way gets the same number of tokens (1,500 and 3,000)? The last piece that does not fit is cut to the room that is
left. Tokens are counted with the chat model's own tokenizer. The search is the same as in starting point B
(qwen3-embedding 0.6B, cosine). The size limit of a clause piece, 2,000 letters, is about 500 tokens, a common start value.

**Clause numbers.** A line that starts with "17.", "7.1", "15A." or "(2)" starts a new piece. A bare number needs its dot,
or "2016 (the Act)" would count. Items such as "(a)" or "(iv)" do not start a piece, because they belong to the sentence
that introduces them.

**Database port 15432.** Windows refused port 5432 on this laptop ("forbidden by its access permissions", usually a range
that Windows keeps for itself). There is no `.env` yet, so compose and `app/db.py` use the placeholder password of
`.env.example`. The port is open only on this computer.

**What "version" and "hash" mean on a piece.** Hash: the SHA-256 of the document's page text. Version: the name of the cut
(`clause-1`). If either changes, the document's old pieces are deleted and the new ones written in one transaction.

## Phase 4: search by words and by meaning (checked on 26 December 2026)

| Tool | Version | Why | Source |
|---|---|---|---|
| ParadeDB `pg_search` | 0.28.4 in the image `paradedb/paradedb:0.28.4-pg18`, still the newest pg18 tag | BM25 inside PostgreSQL. In 0.28 the index is made with `USING paradedb`, not `USING bm25`; the score is `pdb.score(id)`; `|||` means "any of these words" | https://www.paradedb.com/docs/reference/indexing/create-index , https://www.paradedb.com/docs/reference/full-text/match , https://www.paradedb.com/docs/reference/full-text/score , https://www.paradedb.com/docs/reference/indexing/field-types/text , https://www.paradedb.com/docs/reference/token-filters/stopwords |
| pgvector | 0.8.7 in the image. The tag `v1.0.0` of 8 December 2026 exists on GitHub, but it is not a release page entry and the image does not carry it, so we did not change it in the middle of a phase | Vector column, cosine operator `<=>`, HNSW index (defaults: `m` 16, `ef_construction` 64, `ef_search` 40) | https://github.com/pgvector/pgvector , https://github.com/pgvector/pgvector/tags |
| bge-m3 | via Ollama, MIT licence, 1024 numbers per vector, 8,192 tokens, about 567 million parameters (Ollama tag) | The second embedding model that the plan wanted compared with qwen3-embedding | https://ollama.com/library/bge-m3 , https://huggingface.co/BAAI/bge-m3 |

The combined option `text::pdb.simple('stemmer=english', 'stopwords_language=english')` is on no docs page. We tested it on
the database before using it, and it worked.

**What stays the default.** Meaning search with qwen3-embedding over the clause pieces, an exact scan, the best pieces up to a
token budget, and "I did not find this" below the cosine limit. No other way beat it by more than luck, and many ways were
tried on the same 98 questions, so the best one looks better than it is. The plan said to prefer the simpler way when a gap is
not proven. An independent judge (one fresh model run that did not see my opinion) scored five options: meaning only 7,
meaning and a context line 5, the plain join 3, the context line and the join 4, and "meaning only now, word search kept as a
tool, a router for named papers tested in phase 6" 8. Nothing reached 9. The rule is to take the best fit for the plan and
for our measured facts, so the 8 was taken. It also fits the plan: BM25 and the join were built and tested, only what helps is
kept, and phase 6 asks to send a question to the right source. The judge's one fact that would change its pick: how many real questions name a paper
or a section. Our set has 4 of 98.

**How "more than luck" is decided.** The same paired resampling as before (`bootstrap_gap`). A range that includes 0, also
if it only touches 0, is "not proven".

**How a way is scored.** The same three scores for every way: does every label quote stand whole in the first 1,500 or 3,000
tokens of the result (the last piece is cut to the room that is left), and is it whole inside the first 40 pieces, which is
the list that a reranker will read. Every way ends with the same list size, so a way with a longer list cannot win. A right
piece in the top 5 (hit at 5) is shown as well. The replaced documents stay out, as in phase 3, except in the two rows that
say so.

**BM25 and the questions.** The question goes in as it is. `|||` needs one shared word. The index stems English words, so
"refunded" matches "refund". The stop-word variant is in the table. Hinglish and everyday words are not translated, which is
why the "normal words" group fails for word search. That is phase 6.

**The limit for "not found".** The score is the best cosine of the question. Questions that the documents cannot answer are the
10 of the group "not in the documents", and questions that they can answer are the 98 with a source. The two trick questions
without a source are in neither. The limit is the value with the best mean of two rates: the share of outside questions below
it and the share of inside questions at or above it. Ties go to the lower value, which keeps more answers. It was chosen on one
half and measured on the other half, then the halves swapped (each kind is shared out by turns by id). The limit for the app
was chosen on all questions, and its own rates are too good, because the same questions chose it. It is fitted to qwen3-embedding
with this instruction line; another model needs its own limit.

**What a context line test needs.** `evals/search_methods.py`, `context_pieces`, writes the line in front of every piece inside a
transaction, makes the vectors again, and rolls back, so the stored pieces do not change. It then runs a `VACUUM`, because of fix 16.

**Embedding models are not changed.** bge-m3 is ahead at 3,000 tokens but not proven and worse on Hinglish at 1,500. Its milliseconds
in the table are not comparable: its search runs in Python, the others in the database.

**Starting point C is judged, and the limit is not a win.** C (clause pieces, meaning search, 1,500 tokens, no model call under cosine 0.566) was marked by the same judge and the same code checks as A and B. Right answers: C 50, B 46, A 53 of 110. C against B +4 (likely range -6.4 to 13.6 points) and C against A -3 (-13.6 to 8.2), so nothing is proven, and the pieces, the search and the limit together did not improve the answers by more than luck. The limit stopped 14 questions that the documents answer, and B got 8 of those right where C got 1. B refused all 10 outside questions without any limit. The test "C with the limit off" is open, so the limit stays only until phase 5 shows what it does alone. The limit was chosen on all questions, so its numbers on this run are too good, not too bad.

## Phase 5: put the best clause on top (checked on 27 December 2026, part 1)

**Versions, read from the official pages on 27 December 2026.**
- llama.cpp: the latest release on https://github.com/ggml-org/llama.cpp/releases is tagged v1.2.0 (16 December 2026). We run b13718 and did not change it. Its server page, https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md, says `--reranking` turns on the endpoint `/v1/rerank`, and that a bidirectional reranker such as bge-reranker-v2-m3 needs the whole prompt inside `--ubatch-size`.
- transformers 5.27.1, torch 2.16.0, sentence-transformers 6.3.0, httpx 0.29.0, psycopg 3.3.11 (https://pypi.org). Installed here: transformers 5.27.1 and torch 2.16.0 with CPU only, so Python cannot use the graphics card yet. A torch build for the card is a large download and waits for the part 2 go-ahead.
- bge-reranker-v2-m3: Apache 2.0, https://huggingface.co/BAAI/bge-reranker-v2-m3. A GGUF file is at https://huggingface.co/gpustack/bge-reranker-v2-m3-GGUF (Apache 2.0, Q8_0 is 636 MB, FP16 1.16 GB).
- Qwen3-Reranker-0.6B: Apache 2.0, https://huggingface.co/Qwen/Qwen3-Reranker-0.6B. Its card shows `CrossEncoder` from sentence-transformers and the yes/no logit method in transformers. Qwen publishes no GGUF of it. Community GGUF files exist; we do not know if llama.cpp scores them like the card does, so part 2 checks that before trusting one.

**The list holds 50 pieces, as the plan says.** Part 1 first used the 40 pieces saved in phase 4 (`phase-4-c.json`). Part 2 made the lists again with 50 (`evals/make_pool.py`, `RERANK_POOL`, saved in `phase-5-pool.json`), because the plan asks for the top 50. The first 40 pieces are the same set as in phase 4 for all 110 questions; in 4 questions (q-011, q-043, q-086, q-087) two neighbouring pieces swapped places, which looks like equal scores and does not change which pieces are in the list. The effect of 50 against 40: a right piece outside the first 5 but in the list went from 38 to 42 questions, and the whole quote in the list from 67 to 72 of 98.

**Two ways to run a reranker, one interface.** `rerank(question, pieces, scorer)` takes any function that gives one score per text. One scorer asks llama-server (fast, on the card, bge as GGUF). The other is `CrossEncoder`, which loads both models in the way their cards describe. Part 2 measures both on the processor and, where it works, on the graphics card.

**How an order is scored.** MRR and nDCG at 5 use the places of right pieces, and "right" is the same test as in phase 2 (a piece that holds 30 letters in a row of a label quote on a source page). Because pieces are cut one way here, these two scores can be compared between orderings. The measure that matters for the answer stays the same as in phase 3 and 4: is every label quote whole in the K pieces sent to the model, and how many tokens did they take. K is 1, 2, 3, 5 and 8. Each reranker is compared with the search order on the same questions and with the same paired luck check.

**Database password.** `app/db.py` now reads `POSTGRES_PASSWORD` and `POSTGRES_PORT` from the environment first and from `.env` second, in one place (`setting`). The file is read with no output. Special characters in a password break an address string, so the parts are given to the driver one by one. PostgreSQL uses `POSTGRES_PASSWORD` only when its data volume is first made, so a password written into `.env` later does nothing for a database that exists. `uv run python -m app.db_password` connects with the old password (`change-me`, or `OLD_POSTGRES_PASSWORD`), sets the one from `.env`, and prints only "password changed". It was run once on 27 December 2026 on this computer.

## Phase 5, part 2: which reranker, and how it was measured (27 December 2026)

**Files.** bge-reranker-v2-m3 as a GGUF file, Q8_0, from https://huggingface.co/gpustack/bge-reranker-v2-m3-GGUF (Apache 2.0, 635,676,416 bytes, sha256 a43c7c9b...aaa1d3), run in llama-server. Qwen3-Reranker-0.6B as a GGUF file, Q8_0, from https://huggingface.co/ggml-org/Qwen3-Reranker-0.6B-Q8_0-GGUF (Apache 2.0, 639,153,184 bytes, sha256 22c9979c...429a48), run in llama-server. Qwen publishes no GGUF of this model itself. The weights for the processor runs are the official ones: https://huggingface.co/BAAI/bge-reranker-v2-m3 and https://huggingface.co/Qwen/Qwen3-Reranker-0.6B. Server command, the same for both: `llama-server -m FILE --host 127.0.0.1 --port 8081 -t 4 -np 1 -c 2048 -b 2048 -ub 2048 -ngl 99 --reranking --load-mode none`. The page of llama.cpp could not be read word for word for the format of the reply, so the scorer was tested against the real server: it asks with `texts` and reads a list of `index` and `score`.

**A bad conversion was found and replaced.** The first Qwen3 file, from a community repository (dengcao, 639,150,432 bytes, sha256 8b5337e5...dd089c49), gave a plainly right text the score 0.00000007, the server warned that the file has no pooling type, and Qwen looked worse than plain search (MRR 0.199, 30 questions with a right piece in the top 5). The ggml-org file gives 0.906 for the same text. These four numbers were noted by hand during the run and are not in a results file; the file's size and hash above are. The first file was never used for a result in this repository. It is still in `~/models`; deleting it is the owner's decision.

**Time on the processor.** bge, 20 questions, 50 pieces each: median 26.9 s per question. Qwen3 loaded as bfloat16 by default, and one question took 662 s; a run of 20 questions was stopped after 30 minutes with nothing saved. `cross_encoder_scorer` now loads float32 (see fix 25). On the card both models take about 1.4 s per question for 50 pieces (measured while another job used the processor, so slightly high).

**Choice: Qwen3-Reranker-0.6B.** An independent judge (one fresh run, which saw only the plan and our numbers) scored six options; the best was "Qwen3, then answers for the top 3, top 5, top 8 and the top 5 with the best piece last, against C without the limit" with 9 of 10. Others: Qwen3 with five answer files including bge 7, Qwen3 with two answer files 6, both rerankers at top 5 only 5, bge because the plan names it first 3, no reranker 1. The risk the judge named is real and stays in the docs: Qwen3 was chosen on search scores and on tokens, the gap to bge is not proven (MRR -0.020 to +0.134, whole quote at 5 pieces -3.1 to +14.3 points), and bge was not tested on answers. Qwen3 against the search order is more than luck for the whole quote at every K we tried; bge is more than luck on MRR and at 8 pieces only.

**Choice: 8 pieces, and the limit for "not found" removed (27 December 2026).** Right answers of 110, judged by Gemma 4 12B and then by code: C with the limit 50, C without the limit 58, Qwen3 with 3 pieces 59, 5 pieces 65, 8 pieces 76, 5 pieces with the best one last 68. The luck checks (same questions, 10,000 resamples) are in the README by script. Limit off against on: +8 points, more than luck, so the limit goes (fix 26). 8 pieces against C without the limit: more than luck. 8 against 5: more than luck. 5 in reversed order against 5: not proven, so the order did not matter here. The file of C without the limit (`phase-4-c-no-limit.json`) was made by a small one-off script that is not in the repository: it kept the 88 rows of C that the limit did not stop (same prompt, so same answers) and asked the model again only for the 22 stopped rows. Nobody can repeat it from the repository alone. This is the new default: meaning search for 50 pieces, Qwen3 reranker, 8 pieces, no limit. Three things are not clean. 8 is the largest number tried and was chosen on the same 110 questions, so the real gain is a little smaller. We did not try 10 or 12. The seconds in the answer files are not valid, because four questions ran at once; one question alone takes a median of 5.1, 5.1 and 5.8 s for 3, 5 and 8 pieces, plus about 1.4 s for the reranker (`phase-5-times.json`, 10 questions, on the charger). And the judge is the same model as in phase 2 to 4, whose mistakes are measured in phase 8.

**Memory.** The chat model takes 6.7 of 8.2 GB on the card. The reranker (about 0.6 GB) fits next to it. The embedding model in Ollama (1.2 GB) does not fit next to both. The real app needs one of them to run on the processor; it is not decided and not measured.

## Phase 6: better questions, and old against new rules (27 December 2026)

**Versions.** No new tool. The chat model (Qwen3.5 9B Q4), the embedding model (qwen3-embedding:0.6b in Ollama) and the reranker file (ggml-org Qwen3-Reranker-0.6B Q8_0) are the ones of phase 5.

**One try per way, prompts written once.** The plan names seven ways: rewrite, several versions, split, step-back, an imagined answer (HyDE), filters and a router. Each was run once with its first prompt (`evals/prompts/`). The model texts were made once (`evals/make_texts.py`, saved in `phase-6-texts.json`, 770 outputs, none broken) and every score reads that file, so a score never depends on a second model run. Variants (for example the reranker reading the rewrite) were not tried.

**Rules that are the same for every way.** Every way gives the reranker exactly 50 pieces, so a way cannot win with a longer list. The original question always searches too, and the lists are joined by place (`join_lists`), so a bad rewrite costs some places and not everything. The reranker and the answer model read the user's own question. Split is the exception: each part reranks its own pieces, and the parts take turns, so each need keeps a place near the top. The imagined answer is embedded without the query line, because it plays a document. Filters keep a paper without a date (faq-website). The router first looks for a paper named in the question by code, then uses the model's route.

**Each pair is scored once.** The reranker scores every (question text, piece) pair once, and all ways are ordered from these saved scores (`phase-6-pairs.json`). The baseline made this way equals the phase 5 order for all 98 questions with a label, and the new search for the baseline equals `phase-5-pool.json` for all 110, so nothing drifted.

**How a way would be kept.** Main score: every label quote whole in the first 8 pieces (the default since phase 5), against the baseline on the same 98 questions. A way is kept only when its paired gap range is above 0, its net gain is above what the best of seven useless ways reaches by luck (`best_by_luck`: one coin per question flips that question's change for all ways at once, 10,000 rounds, the value reached 95 times in 100), and no group loses more than 2. Two guesses were written down before the run: rewrite helps normal words and Hinglish, split helps questions with two sources. We did not split the questions into halves, because no prompt was changed after a result was seen; `best_by_luck` covers the risk of picking the best of many.

**Result: no way is kept.** The bar from `best_by_luck` was 4. The best way was step-back with 53 of 98 (3 won, 0 lost). Both guesses failed. The numbers are in fix 28 and `phase-6-scores.json`. The prompts were written by someone who had read all 110 questions, so even these small gains may be too good; a fresh set of everyday-word questions would be the honest test.

**Old against new: a note, not a filter.** Whole documents that a newer one replaces (faq-2019, order-35-2022) were already left out of search (phase 3). For single rules, a filter or a lower rank cannot help, because the new words are often not among the 50 pieces at all. So a piece that holds old, wrong or outranked words gets one NOTE line in the prompt, with the words that count instead and the day the change counts from (`app/replaced.py`, `data/replaced.csv`). The note is made when the prompt is built, not stored in the database, so vectors, word search and the reranker see the same text as before and no column was added. Every quote and every replacing quote in the list is checked against the page text by `evals/check_labels.py`. Not done, and in "Later": a note on the new piece that names the old words, and letting an old document into search when the question names it or asks about a day before the change. Two pairs get no note, because our documents do not settle them: section 29(4) against FAQ answer 30, and section 19(10) against model form clause 7.2.

**Not settled by our documents.** Which rule covers an agreement signed before a change; when faq-website replaced faq-2019; whether the open-parking clause of Order 54/2024 page 4 still belongs in the model form. No note decides these.

**The note and the swap are both removed from the default.** The note gave 76 of 110, the same as phase 5 (fix 29). One more try was allowed, with one change only: the old words cut out of the prompt text and the new words put in brackets in their place, where the new words are on record (fix 30). The rule to keep it was written into the progress notes before the answers were made: total at least 76, and "old against new" plus "sources disagree" above 11. Result 74 and 12, so it was removed, and no third try was made. The app prompt is `answer-1` again and the pieces go to the model unchanged, so the default answers are the judged phase 5 answers (76 of 110). `app/replaced.py`, `data/replaced.csv` and their tests stay, because `evals/run_e.py` repeats the swap test with `evals/prompts/answer-3.txt`, and because a later phase may try the swap again inside another answer form. The note-only run (prompt `answer-2`) cannot be repeated from today's code, because `with_notes` now swaps the replaced words; it can be repeated from commit 3169aa5. Point 3 of the plan for this phase ("an old rule never wins over the new one") is not reached.
## Phase 7: answers I can trust (27 December 2026)

**Versions.** No new tool. The chat model, the embedding model, the reranker file and the judge (Gemma 4 12B) are the ones of phase 6. The forms are sent as `response_format` with a JSON schema. A reply that does not read as JSON, for example one cut off at the token limit of 1,000, counts as a fault (`ask` in `app/checked.py`).

**What "exact" means for a quote (`app/quotes.py`).**
- The same: line breaks, spaces (also missing ones, the PDF texts have both), capital letters, the kind of quote mark, the kind of dash, the marks . , ; : at the two ends, and stars for bold.
- Not the same: any other word, number or comma, or another order.
- "..." cuts a quote into parts. Every part must be there, in the order of the clause, with at least 10 letters. The whole quote needs at least 20 letters without spaces, the same as the labels.
- A quote may not start or end inside a word or a number: "able to" is not in "unable to", "5 per cent" is not in "1.5 per cent".
- One bad quote stops the whole answer, also when the others are real. Code cannot know which part of the answer leans on which quote.
- Quotes inside the answer text are checked too (`app/cited.py`), because the user reads them.
- When the words are right but the clause number is wrong, code gives the number of a clause that holds the words (fix 35). The words are never changed by code.

**The order of work (`app/checked.py`).** The model writes the answer freely with the default prompt `answer-1`, then proves it in a form in the same talk (`proof-1`): quotes with clause numbers, and whether the quotes answer every part of the question. A follow-up keeps the whole talk, so the model sees what it wrote, and the server can reuse its work on the same start. If code finds a fault, the model gets the list of faults and one more try (`quote-again-2`), which writes the whole answer again. A second fault gives "I am not sure". The answer that goes out lists every quote with the document and page that code found, not the ones the model named. The forms that put the answer inside the form were tried first and removed (fixes 32 to 34).

**How it is measured (`evals/trust_scores.py`).** "Right answers" is the judge of phase 2 (`judge-1`). "Quotes support the answer" is a second judge prompt (`support-1`) that sees only the quotes that code found word for word, so a made-up quote supports nothing, and an answer without a real quote fails without the judge. "Statements without a quote" are counted by code: sentences of four or more words with no real quote on their line and no number of a clause that a quote proves (`evals/quote_measures.py`). The old free answers and the new answers are read by the same code. "Not sure" and "not found" both count as a refusal, and "not sure" is also counted alone. Each file is compared with the one before it, on the same 110 questions, with the luck check of phase 2.

**Rules written before the judge.** For the proof (fix 36): keep it if confident and wrong is below 32 (phase 5), the likely range of right answers against phase 5 includes 0, and at most 10 of the 100 answerable questions are refused. For the second search (fix 37): keep it as the default only if it has more right answers than the proof alone and not more confident wrong ones. `evals/phase_7_tables.py` applies both rules to the files and writes the result into the README.

**The second search.** Only when the model says the quotes do not answer every part, or says "not found". It then writes one search line in the words of the law (`search-again-1`), which goes through the default search (meaning, 50 pieces, Qwen3 reranker, 8 kept). The old and the new clauses take turns, and still 8 go to the model, so the prompt does not grow. At most two searches. The second run took over the rows whose clauses fitted in the first run, so only the search differs between the two files. The line about "as prescribed" in `proof-1` was written after reading the failures q-056 and q-064, so the 110 questions are not a blind test of it.

**Memory, corrected.** Phase 5 wrote that the embedding model does not fit on the card next to the chat model and the reranker. Measured in this phase (by hand, not in a results file): chat model with 4 slots, reranker and the Ollama embedding model together use 7.7 of 8.2 GB, and one more search takes about 0.9 s. So the real app can run all three on the card.

**One door for the later phases (`app/ask.py`).** `ask(question, conn)` does the measured default: 50 pieces by meaning from the documents that search uses, the reranker keeps 8, then `checked_answer`. Whether it searches again is the constant `SEARCH_AGAIN`, set by the rule of fix 37. The reranker address comes from `RERANK_URL`, else port 8081.

**Answers for the labeller.** `evals/answers_to_mark.py` draws 100 of the 110 questions with the seed 7 and writes id, question, facts, label quote and answer of the final version to `private/answers_to_mark.csv`, without any verdict, for the labeller run of phase 8.

## Phase 8: can we trust our own scores? (27 December 2026)

**Versions.** Ragas 0.4.4, the newest stable release on PyPI (14 November 2026, not yanked, Apache-2.0, Python 3.9 or newer), checked on https://pypi.org/pypi/ragas/json and https://pypi.org/project/ragas/ on 27 December 2026. How to give it a local model, and the names of the metrics, are from https://docs.ragas.io/en/stable/howtos/llm-adapters/, https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/ and https://docs.ragas.io/en/stable/howtos/migrations/migrate_from_v03_to_v04/ (same day). It sits in its own dependency group `ragas` (`uv run --group ragas ...`), so the app and the GitHub check do not install its 81 packages. No other new tool.

**Ragas stays on this machine.** It talks only to the local judge server, through the OpenAI client with a local address. Its usage reports are off: `RAGAS_DO_NOT_TRACK=true` is set before Ragas is imported, because the source (`ragas/_analytics.py` in 0.4.4) reads it once and keeps the answer. LangSmith tracing, the Hugging Face hub and `DO_NOT_TRACK` are switched off the same way (`QUIET` in `evals/ragas_setup.py`). The texts of the clauses are read from the database for each row and are not written to the results file.

**Which Ragas scores, and on which answers.** Three scores of `ragas.metrics.collections`, each set beside the mark of ours that asks the nearest question: faithfulness (are the claims of the answer in the clauses?) beside the support judge, factual correctness beside the labeller and the judge, context recall beside "the whole label quote reached the model". Factual correctness runs in the mode "recall". Read in the 0.4.4 source, it is tp / (tp + fn): tp counts the claims of the answer that the facts support, fn the claims of the facts that the answer does not support. So it is not the same as our rule "every needed fact is in the answer"; it is the nearest of the three modes. A Ragas score of 1.0 counts as a pass. Ragas took about 71 s for one answer on one slot of 8,192 tokens (5 answers in 353 s, timed by hand), so all 100 would take about two hours. The scores were made on a fixed sample instead: 4 answers from each of the 8 groups, drawn with the seed 8 (`sample` in `evals/ragas_run.py`; seed and ids are saved in `phase-8-ragas.json`). Four of the five trial answers are outside the sample; they stay in the file and are left out of the comparison. `evals/ragas_why.py` saves the inside steps of Ragas (its claims and its verdict on each) for a few answers, to read why a score differs from ours.

**What Ragas is used for.** The run was cut off after 18 of the 32 drawn answers (fix 43). It was not continued, because the graphics card was planned for other work; the 18 are reported as they are, and the README names the three groups without a score. The inside steps were made again for 4 answers chosen by hand among the differences: q-006 and q-013 (right answers with factual correctness 0.0), q-025 (the only answer that Ragas passed and the labeller failed) and q-044 (Hinglish, faithfulness 0.4). For all 4 the steps give the saved scores. They show that Ragas follows the form of our answers and the length of our facts as much as the answers (fix 42). So no decision uses Ragas, and the judge, measured against the labeller, stays the measure. The formulas were read in the 0.4.4 source: `ragas/metrics/collections/faithfulness/metric.py` (the share of statements with verdict 1) and `factual_correctness/metric.py` (recall = tp / (tp + fn), tp from the answer's claims checked against the facts). The error that broke 7 scores was read in the instructor 1.18.0 source: it is raised when the reply stops at its token limit.

**Cohen's kappa.** kappa = (p_o - p_e) / (1 - p_e): p_o is the share of answers on which the two agree, p_e the share they would agree on by chance, from how often each one says "pass". Checked on https://scikit-learn.org/stable/modules/generated/sklearn.metrics.cohen_kappa_score.html (version 1.10.0) on 27 December 2026. It is eight lines in `evals/agreement.py` with a worked example in the tests, so scikit-learn is not added for one formula. When chance agreement is 1 (both always say the same word) kappa has no value, and the code stops with an error instead of printing a number.

**What is compared with the labeller.** The labeller's 100 marks (`evals/answer_marks.csv`, made blind in a separate run) against the judge verdicts saved in `phase-7-answers-search.json` for the same ids. A mark "unsure" would be left out and counted; there were none. Verdicts made by code (a refusal where the documents have the answer) are counted apart from verdicts made by the model, because only the second kind measures the judge. The 18 disagreements were read by hand and each got one cause (`phase-8-disagreements.csv`).

**The judge is not changed in this phase.** Every score from phase 2 to phase 7 uses `judge-1`, and the gate compares new answers with them. A new judge prompt tuned on these 100 marks would be measured on the rows it was tuned on. It goes on the list for later, with a split of the rows.

**How the weak spots are tested.** Each of the 97 answers that the model judged is changed in one way at a time, and the judge marks it again. "Again" is the same text a second time: how often the judge changes its mind for no reason (the noise floor). "Long" adds one fixed paragraph with no facts. "Order" reverses the paragraphs. The books test order with two answers side by side; our judge marks one answer at a time, so order is tested inside one answer, which must not change the verdict (DMLS p122 to 124). "Own style" compares a rewrite by the judge model with a rewrite by the answer model, both with the same prompt (`restyle-1`). A rewrite is used only when code finds every number, number word and source quote of the first answer in it, so the two rewrites differ in who wrote them and not in their facts. "Long" and "order" are compared with "again", not with the first verdict, so the noise is the same on both sides. The rule was written before the judge ran: a weak spot is a gap in passes whose likely range leaves out 0 (`evals/judge_test_scores.py`).

**Likely ranges.** One way for every score: draw the questions again with replacement 10,000 times (seed 0) and keep the middle 95 in 100 (`likely_range` in `evals/metrics.py`). Two versions on the same questions are compared by the paired gap of phase 2. The hidden set and the daily set have other questions, so their gap is drawn from each set on its own (`unpaired_gap` in `evals/score_ranges.py`).

**The hidden set, used once.** The version that won phase 7 (`app/ask.py` with the second search), run once by `evals/hidden_run.py`, with the same token limits as phase 7. Nothing is tuned on it after this. The rows stay in `evals/hidden/`, which Git does not see; only totals, counted by group, go to `evals/results/phase-8-hidden.json`. The script was first run on 10 daily questions, and matched the phase 7 file in pieces, status, searches and quotes for all 10. Questions whose label is not sure are left out and counted. To see why the score is lower without opening a row, the totals also count the right answers among those where the whole label quote reached the model and among those where it did not; the daily answers are counted by the same code (`evals/phase_8_hidden_table.py`). When a step on the hidden set breaks, only the type of the error is printed, so no row can reach the screen.

**The score gate (`evals/gate.py`, `evals/gate.json`).** GitHub has no models, so the gate checks the saved files. It fails a pull request when:
- the prompt versions in the code are not the ones the answers were made with, or a file on the answer path changed since then (a short sha256 of 16 files, line ends made the same first, because Windows and GitHub write them differently). After a new run, `python -m evals.gate fingerprint` gives the new list;
- the judge prompt is not the one whose agreement was measured, or its kappa is below 0.379, the lower end of today's likely range;
- the candidate has fewer right answers or more confident wrong ones than the baseline, more than luck (the paired gap of phase 2); a group loses more than 2 right answers (the rule of phase 6); or fewer questions whose answer is not in the documents are refused.
Today the baseline and the candidate are the same file, so the gate checks that the code still matches the answers. A new phase that makes better answers names its file as the candidate.

## Phase 9: the web API and the page (checked on 27 December 2026)

| Tool | Version | Where checked |
|---|---|---|
| FastAPI | 0.168.5 | https://pypi.org/project/fastapi/ |
| Uvicorn | 0.58.0 | https://pypi.org/project/uvicorn/ |
| React and React DOM | 19.3.1 | https://www.npmjs.com/package/react |
| Vite | 8.4.6 | https://www.npmjs.com/package/vite |
| React plugin for Vite | 6.4.0 | https://www.npmjs.com/package/@vitejs/plugin-react |

**The PDF is the body of the request, not a form.** A form upload can be written to a temporary file first. This way the file is only in memory, so there is nothing to delete, also when the check fails.

**One PDF read at a time.** The PDF library may not run in two threads at once, so the lock in app/main.py is held only while a PDF is read. A second check waits for that read, not for the model step.

**The model may find a change, but never call a clause fine.** The rule for keeping the model step would also have allowed the third run, which had more right answers. We took the safer version, because two sets of papers each showed one wrong "matches" (fix 47).

**Four runs on the same public agreements.** The rule did not change, but the step changed after each run, so the public score is no longer a fresh test. The hidden agreements in phase 12 are the fresh one.

**Only the measured model.** The check sends clauses only to the model named in `ANSWER_MODEL` (`app/llm.py`), after a look of at most 3 seconds. Another model at the same address, such as the judge, counts as no model: code alone answers, and the answer says "code only".

**The review fixes had a rule before the first fix.** Keep a fix only if the wrong "matches" of the first review set go down, made stays at 67/72 or more and public at 28/47 or more (code only), worst mistakes stay 0 there, and every safety test passes (fix 50). A fix that lowered a right answer or a reason on the public set, even inside the rule, was made narrower first.

**The fresh review set is not used for changes.** The first set was fitted in the end, so its count is no longer a test. The second set was written after the fixes, in a separate run of a language model that did not see the matching code. Its 7 wrong "matches" of 30 are kept as known failures, not fixed in this phase, so that one count of the worst mistake stays honest until the hidden agreements are used in phase 12.

**The gate fingerprint was renewed without new answers.** `app/llm.py` is on the answer path. Phase 9 only added `ANSWER_MODEL`, `answer_model_is_on()` and a `timeout` argument whose default is the old 30 seconds; `chat`, the embedding, search, `checked.py` and the old prompts did not change (the diff against 5dd485e was read before). So the saved answers still belong to the code, and `python -m evals.gate fingerprint` was run without a new answer run.

**The question page uses the measured answer without a change.** `POST /ask` calls `ask()` of phase 7. The page needs the quotes apart from the answer, so `app/question.py` takes them from the form that the answer was printed from. A test does this for all 96 saved answers and finds the same words.

**No answer is better than an answer from another model.** If the model server is off or runs another model, the question page says so. An empty database also gives an error, because "I did not find this" would be untrue then.

**500 letters for a question.** The longest test question has 308. The page and the server have the same limit.

## Phase 10: do we need the famous extras? (pages read 27 December 2026)

**Rules first.** Each extra has a rule to keep or drop it, written before its first number: same questions, same label quotes, same number of pieces. When several ways are tried, the gain must also beat the best of as many useless ways (`best_by_luck`).

| What | Version, licence | Why | Page |
|---|---|---|---|
| sentence-transformers | 6.3.0 (11 Nov 2026), Apache 2.0 | One library for training, late interaction and page pictures (`MultiVectorEncoder`, since 6.0). So no new package such as PyLate or colpali-engine | https://pypi.org/project/sentence-transformers/ , https://huggingface.co/blog/multi-vector-encoder |
| Qwen3-Embedding-0.6B | 595.8M numbers, 1.19 GB, Apache 2.0 | The model we use now, so training starts from today's search | https://huggingface.co/Qwen/Qwen3-Embedding-0.6B |
| peft | 0.22.0 (19 Nov 2026), Apache | LoRA: trains 10.1M numbers, not 595.8M | https://pypi.org/project/peft/ , https://sbert.net/examples/sentence_transformer/training/peft/README.html |
| torch for the card | 2.16.0, build cu132, 0.57 GB | Only in an own environment for training | https://download.pytorch.org/whl/cu132/torch/ |

**Late interaction models** that fit on 8 GB:

| Model | Size | Licence | Note |
|---|---|---|---|
| lightonai/LateOn (tried) | 149M, 0.6 GB | Apache 2.0 | English. Best score of the small ones on its own card |
| lightonai/GTE-ModernColBERT-v1 | 149M, 0.6 GB | Apache 2.0 | English |
| answerdotai/answerai-colbert-small-v1 | 33M, 0.13 GB | Apache 2.0 | English |
| lightonai/mLateOn | 307M, 1.2 GB | Apache 2.0 | Ten languages, no Hindi |
| LiquidAI/LFM2.5-ColBERT-350M | 353M, 0.7 GB | LFM 1.0, own terms | Not taken: the licence is not a usual open one |

**Page pictures:**

| Model | Size | Licence | Note |
|---|---|---|---|
| ModernVBERT/colmodernvbert (tried) | about 250M, 1.0 GB | MIT | English |
| vidore/colSmol-256M | 256M in its name, size not checked | MIT | |
| vidore/colqwen2.5-v0.2 | 3.75B, 7.5 GB | base Apache 2.0, addition MIT | Over the limit of 3 GB for a download |

Pages: https://huggingface.co/ followed by the model name.

- The links stay a result file, not a database table, because the experiment lost. A table that nothing reads would be dead code.
- LoRA and not the whole model: 9.53 GB for the numbers of the whole model, 1.35 GB with LoRA (`phase-10-training-memory.json`, counted, not measured; the texts in work come on top).
- The wrong example is the closest piece that does not hold the quote of the answer.
- Every tenth piece is for validation, whole pieces, so no text stands on both sides.
- Closeness to a test question: 0.6 by words, 0.85 by vectors, and a shared line in the quote. All three are strict guesses, set before the count, not tuned.
- The training has its own environment, so the project keeps its processor build of torch.
- `\w` in Python cuts the vowel signs out of Hindi words, so closeness and the cache split at spaces.
- **The rule stayed when the trained model came close.** The joined list won 7 questions, and luck reaches 7. Its gain in the first 8 pieces is large, but that measure was not in the rule, so it is an idea for a later test with its own rule.
- **New answers for the gate.** The stop in `app/checked.py` is on the answer path. Only questions whose first form did not fit can reach it, so 35 are answered again and 75 taken over from `phase-7-answers-proof.json`; the judge marks all 110 again. A new fingerprint alone would also have made the gate green, and would have been wrong: the gate cannot see whether answers belong to the code.
- The baseline of the gate stays the phase 7 file.

## Phase 11: attacks, limits and Docker (checked on 27 December 2026)

| Tool | Version | Where checked |
|---|---|---|
| Python image | 3.13.18-slim | https://hub.docker.com/_/python |
| Node.js image | 24.24.0-slim | https://hub.docker.com/_/node |
| uv in the image | 0.11.25, the version on the laptop. 0.14.0 is out | https://pypi.org/project/uv/ |

**Each check runs in its own process.** A Python thread cannot be stopped from outside, so a time limit on a thread would only hide a check that still runs. A process can be ended. It costs about 0.2 seconds for each check. The PDF goes in through its input, so still nothing is written to the disk.

**One limit for all users, not one for each user.** The limit protects the laptop. Behind a tunnel all users can also have the same address.

**One PDF is read at a time.** The PDF library may not run in two threads at once. A second check waits for that read, up to `MAX_SECONDS`, but not for the model step. This replaces the waiting of phase 9.

**The page is drawn to find hidden and unread words.** The drawing comes from the same PDF library (pypdfium2), so there is no new package. Reading a picture would need text recognition, which is slow and makes its own mistakes, so the page is only named.

**Votes have fixed words only.** A free text field could hold a name. The id in a vote is the id of the check in the log, and only a check that this app made can get a vote.

**Hiding is the second safety net.** The first rule is that no text goes into the log. `app/hide.py` cannot find a name in free text, in small letters or in Marathi script, and it does not look for addresses.

**The attack files are not in Git.** `evals/attacks/cases.json` is, and `evals/make_attacks.py` makes the files from it.

**Keep rules before the numbers.** Each change had to hold: 0 wrong "matches" on the attack files, all normal files unchanged, made and public agreements not lower, and no new wrong "matches" there. The false letter table breaks the first point. It stays as a named gap, because only text recognition could find it.

**"Not sure" is a good result for an attack.** A hidden or unread part can only make a clause worse, never better. The price: an honest agreement with a picture of words also gets "not sure".

**Seen or not seen, in place of a list of tricks.** The first version looked at colour, size and place. The review found 12 more ways to hide a clause. Comparing each letter with the drawn page stopped them all. The checks of colour and size stay, because the drawing cannot show white letters on top of other words.

**A question and a check have their own count.** `CHECKS_PER_MINUTE` and `QUESTIONS_PER_MINUTE` are separate, so many questions do not stop the checks. A refused file and an empty question do not count.

**The model step ends after 120 seconds.** Code has finished before the model starts, so its result is complete and the user gets it. The call that was given up is not stopped and can run on for a while.

**Recorded results on the demo page.** It is static and made by script from saved files, so it needs no model and takes no upload. The agreements are picked by a fixed rule, the questions too, so nobody can choose the good ones. Nothing is online; that is asked for each time.

**The page tests on GitHub use only Node.** `node --test` needs no package, so nothing is installed for it. The checks on GitHub do not build the page or the Docker image.

**A time rule for computers without a graphics card.** Fast enough means a median of at most 5 seconds and no question over 10. It was written into `evals/time_rerank_cpu.py` before the first time was measured.

**Secret scan: gitleaks 8.30.1.** One program, fixed by version and hash, MIT licence (https://github.com/gitleaks/gitleaks, read 1 January 2027). Its page says that it is feature complete and gets only security patches. It reads every commit, because a deleted key stays in Git. `.github/gitleaks.toml` leaves out one line of our result files: the name of a model in "token_model" looked like a key.

**No Phoenix.** It was planned for traces. Its strength is to show each step with its input and output, and here these are private. Without the text, size, time and use of each step are left, and one log line of our own shows them. What we lose: no page to click through and no charts, and a wrong answer must be asked again to see its text. It was not tried or measured.

**The models stay outside Docker.** They need the graphics card and already run on the computer. Containers reach them at `host.docker.internal` (https://docs.docker.com/desktop/features/networking/networking-how-tos/, read 1 January 2027). The page does not say if this works for a server that listens only on 127.0.0.1. Tried on 1 January 2027 on this laptop (Docker Desktop, Windows): it reached the chat server and Ollama, so nothing has to be open to the network. On Linux without Docker Desktop this may not work.

**The rules are stored by a step that runs once.** So one command is enough. The app does not wait for it, because the check needs no database.

**300 seconds for a question.** The longest of the 110 saved answers took 249.7 seconds and half of them 23.1 (`phase-7-answers-search.json`).

**The memory for equal questions is not used by the app.** `app/cache.py` also keeps a "not sure", and it is not made for several questions at the same time: an answer made before a change of the documents could stay after it. It needs a change and a test before it may be used.

**A second score gate for the agreement check.** The gate of phase 8 reads saved answers. `evals/agreement_gate.py` checks the nine made agreements again by code, because that needs no model. The public ones are left out, because their PDFs are not in Git.

**The honest attack number stands first.** The new attacks were written by a separate reviewer (a language model that had read the code), with the right labels fixed before the run. Every number after a change made for the same files is called tuned.

**Without a graphics card (1 January 2027).** On the processor of this laptop today's reranker needs a median of 55.7 seconds for a question, and the rule allows 5 (`phase-11-cpu-rerank.json`). So it is not for people without a card. Late interaction (LateOn) orders all pieces in about 0.1 seconds after one minute of preparation (`phase-11-cpu-late.json`), and it has the whole label in the first 8 for 47 of 98 questions against 50 with the reranker (phase 10). It is the way to try for them. It is not built into the app, no answers were made with it, and the answer model itself was not timed on a processor.

## Phase 12: the last try for a better score, and the release (1 January 2027)

**The rules came first.** A way had to win more right answers than luck gives with that many tries, with no more confident wrong answers and no fewer right refusals. Then it had to hold on 40 new questions. No way passed the first step, so the new questions were not used.

**Small test before the full one.** Two ways were tried on 44 questions first. That saved time, but the 44 held only easy groups, and the gain of the better way was smaller on all 110.

**The judge stayed as it was.** It often fails an answer for one missing part. A softer judge would give a higher number and no better app.

**The hidden questions are used up.** They were used in phase 8 and once more for this release. A later version needs new ones.

**The demo page is online, the app is not (2 January 2027).** GitHub Pages is free for a public repository and serves only files. So the page shows recorded results, and nobody can send us an agreement through it. It is built again from the code at every merge with the official page actions (https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages).

**The demo page has no library.** It only shows saved texts, so plain HTML, CSS and JavaScript are enough, and GitHub builds it without Node.js. It uses the fonts of the visitor's computer and loads nothing from other sites. The app keeps React, and both share `web/src/words.js`.

**The online page checks a PDF after all (2 January 2027).** In use, people look for the place to add a file, and there was none. The check by code needs no model, so it can run inside the visitor's browser: Pyodide 314.0.8 is Python for browsers (https://pyodide.org), and pypdfium2 5.16.0 has a version for it on https://pypi.org/project/pypdfium2/5.16.0/#files. We tried it first on 15 agreements, the 9 made ones and 6 public blank ones: all eight results were the same as on the computer each time. It took about 5 to 7 seconds for a made one and 9 to 41 for a public one. This replaces "nobody can check a file on the page" above. Nobody can send us an agreement, as before, because there is no server.

**We did not choose a small server or a second checker in JavaScript.** A server would receive private agreements. A second checker would slowly give other results than the first. The price is a first load of about 16 MB, and no language model, so more clauses are right only in the app (`docs/scores.md`).

**The files for the browser come from our own page.** They are fixed by version and hash (`evals/demo_checker.py`), so the page still loads nothing from other sites. `web/demo/checker.test.js` runs the same Python in every pull request and compares it with the computer.

**The result is shown on the visitor's own pages (2 January 2027).** The first online page put each clause into a list with two quotes. It was hard to see which clause was wrong and where it stands. Now the agreement itself is next to the list, with the clause marked. The pages are drawn by the PDF library that reads them, so nothing new is loaded. We did not show the PDF in the browser's own viewer, because a page cannot put a marker into it.

**The heading says "Ask about", not "wrong".** The check can be wrong, so the page tells the buyer what to ask, and the message to the builder asks for a correction or a reason. Nothing is sent from the page.

**Short names on the result, full names on the first page.** "Free repairs" is quicker to read in a list than "Free repair of building defects". The app keeps the full names.

**The app and the online page share one result screen (2 January 2027).** The app had an older look with a table. A second copy of the new screen would slowly become different, so the app uses the files in `web/demo/` inside its React frame. React keeps the first screen, the questions and the votes.

**pdf.js 6.5.438 draws the pages in the app** (https://www.npmjs.com/package/pdfjs-dist, Apache-2.0, read 2 January 2027). The server forgets a PDF after the check, so it cannot draw a page later. Sending the file again for each page, or keeping it, would be worse. The places of the clauses still come from our own code, so both pages mark the same words.
