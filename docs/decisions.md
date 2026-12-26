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
`data/sources.csv` and stops if a file has changed. Eleven scanned orders were typed from the page images, some only in part.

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
- The scanned pages were typed from the images once. They have had no second reader, and the quote check cannot find a typing mistake there.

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
