# RERA Agreement Checker

This tool helps flat buyers, brokers and lawyers in Maharashtra check an agreement for sale.
It will compare the protected clauses with the official MahaRERA rules and quote both texts.
It will also answer questions about the rules, with exact quotes, or say "I did not find this".

It is not legal advice. A lawyer must confirm every result.

Status: the official documents and the test cases are ready. Two simple ways to answer questions are
measured, so every later change has a score to beat. PDF readers and ways to cut the text are compared,
and the documents are stored in PostgreSQL in pieces cut at clause numbers. Search by meaning and by words is compared.
The agreement checker is not built yet.

## The test cases

We made the answer key before the app. Labels were drafted by a language model from the official sources.
Each label quotes its source, and code checks every quote.

<!-- label numbers: start -->
110 questions: 20 exact number, 20 normal words, 15 hinglish, 15 two documents, 10 old against new, 10 not in the documents, 10 trick, 10 sources disagree

| Clause labels | Files | Matches | Differs | Missing | Not sure |
|---|---|---|---|---|---|
| Agreements that we changed ourselves | 9 | 56 | 10 | 4 | 2 |
| Public blank agreements | 6 | 12 | 25 | 5 | 6 |
| Lists of builders about their own changes | 2 | 2 | 12 | 0 | 0 |

I checked a random sample of 30 labels by hand and agreed with 23. Of 5 more from two kinds that came later, I agreed with 2.
<!-- label numbers: end -->

Every rejected row was made again from the source. Most were rejected because the quote proved only a part of the label,
so all questions and all labels of real agreements were read again for the same mistake. There is also a hidden set that we use only twice.

## Two starting points

Both use the same local model (Qwen3.5 9B on a laptop, 32,768 tokens of context) and the same prompt, on the 110 questions.

- A, no search: the 12 smallest documents go into the prompt for every question. The Act, the 2017 rules and the website FAQ do not fit, so they are left out.
- B, simple search: all 17 documents cut into pieces of 1,000 letters, one embedding model (qwen3-embedding 0.6B), the 5 closest pieces go into the prompt.
- C, added in phase 4: pieces cut by clause (phase 3), meaning search (phase 4) with a text budget of 1,500 tokens, and no call to the model when the best cosine is under 0.566, with the answer "I did not find this".
  The judge and the code checks are the same as for A and B.

A second model from another maker (Gemma 4 12B) judges each answer pass or fail against the facts in the label.
Code decides first when an answer says "I did not find this" although the documents have the answer.

<!-- starting points: start -->
| Score | A: no search | B: simple search | C: clause pieces and limit |
|---|---|---|---|
| Right answers (judge, then code) | 53/110 | 46/110 | 50/110 |
| Said 'I did not find this' when the answer is not there | 9/10 | 10/10 | 10/10 |
| Said 'I did not find this' when the answer is there | 21/100 | 29/100 | 33/100 |
| Median seconds per question | 6.3 | 5.8 | 5.8 |
| Slowest 5 in 100, seconds | 15.4 | 11.2 | 13.67 |
| Mean prompt tokens | 28063 | 1392 | 1466 |
| Questions stopped by the 'not found' limit, with no model call | - | - | 22 |
| Whole label quote in the text sent to the model | - | - | 30/98 |
| Recall@5: mean share of the right pieces in the top 5 | - | 0.255 | - |
| Questions with at least one right piece in the top 5 | - | 38/98 | - |
| MRR (search only) | - | 0.255 | - |

| Group | A | B | C |
|---|---|---|---|
| exact number | 5/20 | 7/20 | 11/20 |
| normal words | 6/20 | 5/20 | 6/20 |
| hinglish | 8/15 | 8/15 | 5/15 |
| two documents | 8/15 | 6/15 | 6/15 |
| old against new | 5/10 | 4/10 | 4/10 |
| not in the documents | 10/10 | 10/10 | 10/10 |
| trick | 8/10 | 6/10 | 6/10 |
| sources disagree | 3/10 | 0/10 | 2/10 |

A has +7 right answers against B. The likely range from resampling the questions is -3.6 to 16.4 points, so the gap is not proven.
C has +4 right answers against B. The likely range from resampling the questions is -6.4 to 13.6 points, so the gap is not proven.
C has -3 right answers against A. The likely range from resampling the questions is -13.6 to 8.2 points, so the gap is not proven.

The limit stopped 22 questions: 8 that the documents cannot answer (B refused those anyway) and 14 that they can answer. Of those 14, C has 1 right and B has 8. C without the limit has not been run, so the effect of the limit alone is not measured.

Causes in 20 failures of A that we read: 13 source left out, 4 wrong reading of a given text, 2 judge too strict, 1 conflict not named.
Causes in 20 failures of B that we read: 15 search missed the right piece, 3 wrong reading of a given text, 1 piece cut the rule in half, 1 conflict not named.
<!-- starting points: end -->

## Reading the PDFs and cutting the text

Four readers read the same 10 pages: 5 scans that we typed by hand, 4 pages with a text layer and many label
quotes, and 1 Marathi page whose text layer is in an old font. All ran on the processor, because the
graphics card holds the chat model.

Then the text was cut in several ways. Every way gets the same number of tokens for the model, so a way with
big pieces cannot win only by sending more text. A question counts as "reached" when every label quote stands
whole in the text that the model gets. This does not depend on the size of a piece, unlike Recall@5.

<!-- phase 3: start -->
| Reader | Label quotes found | Same words as the typed scans | Marathi phrases | Header and footer lines left | Median seconds per page |
|---|---|---|---|---|---|
| docling-devanagari | 41/44 | 0.943 | 2/6 | 3 | 3.35 |
| docling-en | 41/44 | 0.944 | 0/6 | 3 | 4.05 |
| marker | 40/44 | 0.899 | 6/6 | 3 | 0.5 |
| pypdfium2 | 30/44 | 0.531 | 0/6 | 5 | 0.0 |

| Way to cut | Pieces | Median tokens per piece | Quotes whole in one piece | Reached at 1,500 tokens | Reached at 3,000 tokens |
|---|---|---|---|---|---|
| Fixed: 1,000 letters per page (starting point B) | 565 | 217 | 68/98 | 18/98 | 35/98 |
| Fixed, after removing page headers | 558 | 214 | 70/98 | 20/98 | 34/98 |
| At headings | 584 | 29 | 83/98 | 23/98 | 27/98 |
| At clause numbers (kept) | 655 | 95 | 87/98 | 30/98 | 35/98 |
| Small pieces for search, full clause for the model | 1319 | 95 | 87/98 | 28/98 | 36/98 |
| At clause numbers, with a context line | 655 | 127 | 87/98 | 33/98 | 38/98 |
| Small pieces, with a context line | 1319 | 127 | 87/98 | 27/98 | 37/98 |
| At clause numbers, at most 1,500 letters | 702 | 96 | 89/98 | 31/98 | 40/98 |
| At clause numbers, at most 3,000 letters | 623 | 91 | 92/98 | 30/98 | 41/98 |

- At clause numbers (kept) against fixed: 1,000 letters per page, 1,500 tokens: +12 questions, likely range 3.1 to 21.4 points, more than luck.
- At clause numbers (kept) against fixed: 1,000 letters per page, 3,000 tokens: +0 questions, likely range -9.2 to 9.2 points, not proven.
- Fixed, after removing page headers against fixed: 1,000 letters per page, 1,500 tokens: +2 questions, likely range 0.0 to 5.1 points, not proven.
- Fixed, after removing page headers against fixed: 1,000 letters per page, 3,000 tokens: -1 questions, likely range -7.1 to 5.1 points, not proven.
- At clause numbers, with a context line against at clause numbers, 1,500 tokens: +3 questions, likely range -2.0 to 8.2 points, not proven.
- At clause numbers, with a context line against at clause numbers, 3,000 tokens: +3 questions, likely range -3.1 to 10.2 points, not proven.
<!-- phase 3: end -->

What we keep:

- **Docling** reads new PDFs and uploaded agreements. It found the most label quotes, came closest to the typed
  scans and is the only reader that grades its own pages: a page graded "fair" or "poor" is marked "please check".
  Marker read the Marathi page best and is much faster; it lost on scans with tables and gives no grade.
  The official documents keep their checked text: the text layer, and the scans typed by hand, which no reader beat.
- **Clause pieces.** A new piece starts at every clause number such as "17." or "(2)", and a piece stops growing at
  2,000 letters. It is the only change that is more than luck, and only with the smaller budget.
- **Removing page headers.** It is not proven by the score. We keep it because it removes only lines that are not
  part of any rule (checked by a test against every label quote), and a header in the middle of a clause that runs over
  a page would split that clause.
- Pieces are stored with their document, clause, page, date, version and hash. When the text of a document changes,
  its old pieces are deleted in the same step (`app/db.py`).

What we removed: headings (our documents have few, so pieces became tiny or huge), small pieces that send their
full clause, a context line in front of each piece, and other size limits. None was more than luck. The context line
got one more test in phase 4, together with word search (below).

## Searching by meaning and by words

Meaning search compares what a question and a piece are about, with vectors from an embedding model. Word
search (BM25) counts shared words and weighs rare words more. We stored the vectors and a BM25 index in
PostgreSQL, and compared the ways on the same questions as in phase 3. Each way gets the same text budget.
There is one new score: is every quote inside the first 40 pieces? That is the list that a reranker will read in
phase 5. "Not proven" means that the likely range of the gap, from resampling the questions, includes 0.
The last table is the name test: a question that is only the name of a paper, asked for each paper.

<!-- phase 4: start -->
| Way to search | Reached at 1,500 tokens | Reached at 3,000 tokens | Quote in the first 40 pieces | Right piece in the top 5 | Median milliseconds |
|---|---|---|---|---|---|
| Meaning, qwen3-embedding 0.6B, exact search (kept) | 30/98 | 35/98 | 67/98 | 46/98 | 4.5 |
| Words, BM25 | 20/98 | 30/98 | 49/98 | 35/98 | 7.8 |
| Words, BM25 without stop words | 23/98 | 32/98 | 49/98 | 37/98 | 1.3 |
| Words, PostgreSQL ts_rank | 16/98 | 23/98 | 45/98 | 36/98 | 61.3 |
| Meaning and BM25, joined by place | 25/98 | 29/98 | 64/98 | 44/98 | 11.6 |
| Meaning and BM25 without stop words, joined | 27/98 | 32/98 | 65/98 | 44/98 | 5.1 |
| Meaning counted twice, and BM25, joined | 23/98 | 30/98 | 67/98 | 40/98 | 16.2 |
| Meaning and ts_rank, joined | 24/98 | 27/98 | 67/98 | 45/98 | 64.15 |
| Meaning with bge-m3 instead | 33/98 | 44/98 | 66/98 | 51/98 | 90.1 |
| Meaning, with a context line | 33/98 | 38/98 | 66/98 | 46/98 | 4.7 |
| Words, with a context line | 21/98 | 33/98 | 48/98 | 42/98 | 8.3 |
| Both joined, with a context line | 28/98 | 37/98 | 64/98 | 45/98 | 12.4 |
| Meaning, with the replaced documents back in | 32/98 | 38/98 | 65/98 | 44/98 | 4 |
| Same, with an HNSW index | 32/98 | 38/98 | 65/98 | 44/98 | 1.6 |

| New way against old way | 1,500 tokens | 3,000 tokens | first 40 pieces |
|---|---|---|---|
| Words, BM25 against Meaning, qwen3-embedding 0.6B, exact search (kept) | -10 (-19.4 to 0.0), not proven | -5 (-15.3 to 5.1), not proven | -18 (-28.6 to -7.1), more than luck |
| Meaning and BM25, joined by place against Meaning, qwen3-embedding 0.6B, exact search (kept) | -5 (-12.2 to 2.0), not proven | -6 (-14.3 to 2.0), not proven | -3 (-10.2 to 3.1), not proven |
| Meaning counted twice, and BM25, joined against Meaning, qwen3-embedding 0.6B, exact search (kept) | -7 (-14.3 to -1.0), more than luck | -5 (-13.3 to 2.0), not proven | +0 (0.0 to 0.0), not proven |
| Meaning and BM25 without stop words, joined against Meaning, qwen3-embedding 0.6B, exact search (kept) | -3 (-10.2 to 4.1), not proven | -3 (-12.2 to 5.1), not proven | -2 (-9.2 to 5.1), not proven |
| Words, BM25 without stop words against Words, BM25 | +3 (0.0 to 7.1), not proven | +2 (-2.0 to 6.1), not proven | +0 (-4.1 to 4.1), not proven |
| Words, BM25 against Words, PostgreSQL ts_rank | +4 (-2.0 to 10.2), not proven | +7 (0.0 to 14.3), not proven | +4 (-3.1 to 11.2), not proven |
| Meaning and BM25, joined by place against Meaning and ts_rank, joined | +1 (-4.1 to 6.1), not proven | +2 (-4.1 to 8.2), not proven | -3 (-8.2 to 2.0), not proven |
| Meaning with bge-m3 instead against Meaning, qwen3-embedding 0.6B, exact search (kept) | +3 (-6.1 to 12.2), not proven | +9 (0.0 to 18.4), not proven | -1 (-10.2 to 8.2), not proven |
| Meaning, with a context line against Meaning, qwen3-embedding 0.6B, exact search (kept) | +3 (-2.0 to 8.2), not proven | +3 (-3.1 to 10.2), not proven | -1 (-8.2 to 5.1), not proven |
| Both joined, with a context line against Meaning, qwen3-embedding 0.6B, exact search (kept) | -2 (-9.2 to 5.1), not proven | +2 (-7.1 to 11.2), not proven | -3 (-11.2 to 5.1), not proven |
| Both joined, with a context line against Meaning and BM25, joined by place | +3 (-1.0 to 8.2), not proven | +8 (3.1 to 14.3), more than luck | +0 (-5.1 to 5.1), not proven |
| Meaning, with the replaced documents back in against Meaning, qwen3-embedding 0.6B, exact search (kept) | +2 (-2.0 to 6.1), not proven | +3 (0.0 to 7.1), not proven | -2 (-8.2 to 3.1), not proven |
| Same, with an HNSW index against Meaning, with the replaced documents back in | +0 (0.0 to 0.0), not proven | +0 (0.0 to 0.0), not proven | +0 (0.0 to 0.0), not proven |

| The question is | Pieces | Meaning | Words, BM25 | Joined |
|---|---|---|---|---|
| only the name | plain | 2/11 | 8/11 | 8/11 |
| "What does ... say?" | plain | 2/11 | 7/11 | 8/11 |
| only the name | with a context line | 5/11 | 10/11 | 10/11 |
| "What does ... say?" | with a context line | 5/11 | 9/11 | 11/11 |

Best cosine of a question that the documents answer: median 0.652, lowest 0.495. Of a question that they cannot answer: median 0.511, highest 0.642. Meaning search still returned pieces for 10 of those 10 questions.
- cosine limit 0.566, chosen on one half of the questions: on the other half it said 'not found' for 4 of 5 questions that the documents cannot answer, and kept 42 of 49 that they can answer.
- cosine limit 0.600, chosen on one half of the questions: on the other half it said 'not found' for 4 of 5 questions that the documents cannot answer, and kept 35 of 49 that they can answer.
- BM25 score limit 16.819, chosen on one half of the questions: on the other half it said 'not found' for 2 of 5 questions that the documents cannot answer, and kept 35 of 49 that they can answer.
- BM25 score limit 23.093, chosen on one half of the questions: on the other half it said 'not found' for 4 of 5 questions that the documents cannot answer, and kept 11 of 49 that they can answer.

Sizes: 98 questions with a source, of which 4 name a paper such as 'Order 38/2022'. The name test has 11 papers. The limit for 'not found' was measured with 10 questions that the documents cannot answer (5 in each half) and 98 that they can answer. The HNSW index took 0.137 seconds to build, and the planner used it: True.
<!-- phase 4: end -->

What we found:

- **Meaning search stays the default.** No other way beats it by more than luck on the questions with a source.
  Many ways were tried on the same questions, so the best of them looks better than it is. When a gap is not
  proven, we keep the simpler way. An independent judge scored five options for the default, and the best was
  "meaning search now, word search kept as a tool, and a router for named papers tested in phase 6". No option
  reached 9 of 10, so this is for the project owner to confirm.
- **Word search fails on everyday words** ("builder" for "promoter") and wins on names. A question that is only
  a paper name, such as "Order 38/2022", finds that paper far more often by words than by meaning. Meaning search
  returns pieces of the FAQ and the rules, with a cosine close to what it gives any other question.
- **Joining the two lists did not help.** In the table, every join without a context line scores below meaning
  search alone at both budgets. A weak word result takes a place from a good meaning result. Counting meaning
  twice and removing stop words did not fix this. With a context line the join is level with meaning search
  (not proven either way), and it finds a named paper in most cases. That is the case for the router in phase 6.
- **BM25 against ts_rank:** BM25 is ahead at both budgets and in the first 40 pieces, and none of the gaps is
  proven. We keep BM25 as the word search.
- **A context line in front of each piece** helps word search find a paper by its name, but it costs tokens and
  is not proven on the questions with a source.
- **bge-m3** is ahead at 3,000 tokens, but not proven, and it did worse on the Hinglish questions at 1,500 tokens.
  We keep qwen3-embedding and look again in phase 5.
- **No HNSW index.** The index gives the same results as the exact search, and our pieces are searched exactly in a
  few milliseconds, while the model needs seconds. At this size the index is cost without gain.
- **A limit for "not found".** The best cosine of a question that the documents cannot answer is lower than that of
  most questions that they can, but the two overlap. We chose the limit on one half of the questions and measured it
  on the other half, then swapped. The limit of BM25 scores is not stable: it depends on how many words the question has.
  The limit in `app/search.py` was chosen on all questions, so the numbers on the other half are the honest ones.
- **A BM25 index goes stale.** After rows were changed and rolled back, the same query gave other lists (see
  `docs/fixes.md`), until a `VACUUM`. `uv run python -m app.db` now ends with a `VACUUM`.

## What is not good yet

- The judge makes mistakes both ways. Some failures that we read had all needed facts ("judge too strict" above). q-012 refuses in other words and still passes in both. Nobody has measured the judge against the labels yet (phase 8).
- A cannot see the Act, the 2017 rules or the FAQ, and most of its failures come from that.
- Search is still the biggest wall. Clause pieces hold the whole quote for most questions, but the search brings it
  to the model for only about a third of them. Phase 5 adds a reranker, phase 6 better questions.
- Few questions name a paper, so the questions say little about name search, and the name test has few papers
  (the sizes are under the tables above).
- The limit for "not found" rests on few questions that the documents cannot answer, and it is a rough guess.
- The replaced documents are left out of search, as in phase 3. The old rules are what the "old against new" questions
  ask about, so phase 6 must bring them back with dates and "replaced by".
- With 3,000 tokens, clause pieces are no better than fixed pieces. The gain is real only when the room is small.
- C has 50 right answers of 110, against 46 for B and 53 for A. No gap is proven, so phase 4 did not make the answers better
  by a size that we can tell from luck. The judge for C is the same Gemma 4 12B, and its mistakes are not measured yet (phase 8).
- The limit for "not found" has no win so far. B refused all 10 questions outside the documents without any limit. The limit stopped 14 questions
  that the documents answer, and C got 1 of them right where B got 8. We did not run C without the limit, so we cannot say
  how much of that is the limit and how much is the new pieces and search. Phase 5 decides whether the limit stays.
- Hinglish fell from 8 of 15 (B) to 5 of 15 (C). The limit stopped five of the Hinglish questions, and four of them (q-041, q-042, q-043, q-049) were right in B.
- Seven label quotes are longer than what fits in one clause piece at the 2,000-letter limit, so no piece holds them whole.
- Docling drops the hyphen of "sub-section" at a line end, and its OCR cannot read Marathi. A Marathi page is
  marked "please check" and nothing more.
- The 10 test pages for the readers are few, and 5 of them are scans of the same kind of order.

- After the repair, nobody has checked the labels by hand again. The hidden labels were not repaired.
- We have 17 official papers. The official list has more, and one missing order already caused a wrong label.
- Scanned orders were typed once and have had no second reader.
- No open test agreement is a redevelopment project.

## Files

- `data/sources.csv`: the official documents, with date, link and what each one replaces
- `data/protected.csv`: the eight clauses we check, each with its official sentence
- `evals/good_answer.md`: what counts as a good answer
- `evals/questions.csv` and `evals/agreements/`: the test cases
- `app/read_pdf.py`, `app/cut.py`, `app/db.py`: clean the page text, cut it at clause numbers, store the pieces
- `app/search.py`: search by meaning and by words, join two lists, the limit for "not found"
- `docs/decisions.md` and `docs/fixes.md`: why we chose what, and what went wrong
- `docs/design.md`: pictures of how the parts fit

Run the tests with `uv sync` and `uv run pytest`. Start the database first with `docker compose up -d db`;
without it the database tests are skipped.
Download the official PDFs with `uv run python -m data.get_docs`. Store their pieces with `uv run python -m app.db`.
To read new PDFs with Docling, install its group once: `uv sync --group read`.

Source of all rules: Maharashtra Real Estate Regulatory Authority, https://www.maharera.maharashtra.gov.in
