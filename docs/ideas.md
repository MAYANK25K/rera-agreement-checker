# Ideas: what we kept, what we removed, what we did not need

Every idea about finding text, answering from it and testing it, in one place.

- **Kept**: it is in the app or in the tests today.
- **Removed**: we built it, measured it and took it out, or left it out of the app.
- **Not needed**: we did not build it. The reason is in the row. These rows have no score, because nothing was measured.

How to read the scores:

- "Reached" counts the questions where every quote of the label stands whole in the text that the model gets. 98 of our 110 questions have a quote.
- "Right" counts right answers of 110 questions. A second model from another maker marks them.
- "Not proven" means that luck alone could explain the gap. When a gap is not proven, we keep the simpler way.
- All result files are in `evals/results/`.

## Getting the text in

| Idea | Status | Score and reason | Result file |
|---|---|---|---|
| Reading PDFs | Kept | Four readers read the same 10 pages. Docling found 41 of 44 label quotes, Marker 40, pypdfium2 30. Docling won, but it is not in the app. The official papers keep their checked text, and an uploaded agreement is read by pypdfium2, which is fast and can also draw the page | `phase-3-readers.json` |
| Text recognition for official scans | Tested, not in the app | The text of the scanned orders was written down from the page images by a language model. Against it, Docling's text was 0.944 the same, Marker 0.899, the hidden text layer 0.531 | `phase-3-readers.json` |
| Scanned agreements | Tried on one file, not in the app | Docling read one of our agreements from page pictures. Of 8 results, 2 stayed the same with a clean scan and 1 with a bad one. The other ones became "not sure". No clause was wrongly called "matches". The rule asked for 80 in 100, so we did not go on. A PDF without text is refused with a clear message | `scans-try.json` |
| Marathi pages | Not solved, future work | Docling found 0 of 6 Marathi phrases, Marker 6 of 6. The app does not read Marathi | `phase-3-readers.json` |
| Tables | Not needed as an own step | The reader's text is used as it is. One test page is a scan with a table, and there Docling found 1 of 3 quotes and Marker 0 of 3. That is weak, and one page proves little | `phase-3-readers.json` |
| Cut at a fixed size | Removed | Starting point: reached 18 of 98 with room for 1,500 tokens. It cuts rules in half | `phase-3-cuts.json` |
| Cut at headings | Removed | Reached 23 of 98. Our papers have few headings, so pieces were tiny or huge | `phase-3-cuts.json` |
| Cut at clause numbers | Kept | Reached 30 of 98 against 18, more than luck. With 3,000 tokens there was no gain: 35 and 35 | `phase-3-cuts.json` |
| Small piece for search, full clause for the model | Removed | Reached 28 of 98 against 30. Clause pieces are already small | `phase-3-cuts.json` |
| Other size limits for a clause piece | Removed | At most 1,500 letters: 31 of 98. At most 3,000 letters: 30 of 98. Against 30, not proven | `phase-3-cuts.json` |
| Overlap between pieces | Not needed | Not tried. A piece starts at a clause number and may run over a page end, so few rules are cut: 87 of 98 questions have every quote whole in one piece | `phase-3-cuts.json` |
| Removing page headers | Kept | Reached 20 of 98 against 18 with fixed pieces, not proven. Kept as a cleaning rule, because a header can split a clause | `phase-3-cuts.json` |
| Extra information per piece | Kept | No score. Each piece carries its document, clause, page, date, version and hash, and a test checks it (`tests/test_db.py`) | none |
| Comparing the text with the drawn page | Kept | Finds text that a person cannot see. Of 26 attack files from a review, 23 ended in a wrong "matches" before it and 10 after it | `phase-11-drawn-before.json`, `phase-11-drawn-hidden.json` |
| Updates and deletes | Kept | No score. When a document changes, its old pieces go in the same step, and a test checks it (`tests/test_db.py`) | none |
| Access rights per document | Not needed | All stored documents are public, and an uploaded agreement is never stored | none |

## Searching

| Idea | Status | Score and reason | Result file |
|---|---|---|---|
| Embeddings (search by meaning) | Kept | qwen3-embedding: reached 30 of 98 at 1,500 tokens and 35 at 3,000. bge-m3 reached 33 and 44, not proven, and did worse on Hinglish | `phase-4-search.json` |
| Shorter vectors | Not needed | Not tried. They save time and space, but a full search takes 4.5 milliseconds here | `phase-4-search.json` |
| Exact search | Kept | 4.5 milliseconds, and the model needs seconds | `phase-4-search.json` |
| HNSW index | Removed | Reached 32 of 98 with and without it. 1.6 against 4.0 milliseconds is a gain nobody feels | `phase-4-search.json` |
| Word search with BM25 | Kept as a tool, not in the default path | Alone it reached 20 of 98 against 30 by meaning. It finds a paper by its name far better: 8 of 11 against 2 of 11 | `phase-4-search.json`, `phase-4-failures.json` |
| PostgreSQL's own word ranking (ts_rank) | Removed | Reached 16 of 98 against 20 for BM25, not proven, and slower | `phase-4-search.json` |
| Hybrid search, joined by place (RRF) | Removed | Reached 25 of 98 against 30 by meaning alone, not proven. For everyday words the word list is mostly wrong and takes good places | `phase-4-search.json` |
| Weighted join (meaning counted twice) | Removed | Reached 23 of 98 against 30, worse by more than luck | `phase-4-search.json` |
| Reranking | Kept | Qwen3-Reranker-0.6B: MRR 0.318 to 0.464, and reached with 8 pieces 33 to 50 of 98. Both are more than luck. bge-reranker-v2-m3: MRR 0.409 | `phase-5-scores.json` |
| Number of pieces for the model | Kept 8 | Right: 59 with 3 pieces, 65 with 5, 76 with 8. 8 is the largest number we tried | `phase-5-answers-qwen3-gpu-k8.json` and the same with `k3`, `k5` |
| Removing near-copies | Not needed as an own step | Not tried. Whole documents that a newer one replaces stay out of search. With them back in, search reached 32 of 98 against 30, not proven | `phase-4-search.json` |
| Small-to-large | Removed | The same test as "small piece for search, full clause for the model" above: 28 of 98 against 30 | `phase-3-cuts.json` |
| A line of context in front of each piece | Removed | Reached 33 of 98 against 30, not proven. It helps to find a paper by its name: 5 of 11 against 2 of 11 by meaning | `phase-4-search.json`, `phase-4-failures.json` |
| A limit under which we say "not found" | Removed | Right went from 50 to 58 of 110 when we took the limit out, more than luck. But confident wrong answers also rose by 4, and that is more than luck too. It stopped 22 questions, and the documents answer most of them | `phase-4-c.json`, `phase-4-c-no-limit.json`, `phase-8-ranges.json` |
| Late interaction search | Removed | The whole label stands in the first 50 pieces for 74 of 98 questions alone and 77 joined with our search, against 72 today. Luck alone reaches 7 more. On a processor it is far faster than the reranker, so it is the one to try for people without a graphics card | `phase-10-late-scores.json`, `phase-11-cpu-late.json` |
| Search on page pictures | Removed | A right page is in the first 5 for 38 of 98 questions, against 68 today. A larger model was not tried | `phase-10-pages-scores.json` |
| Training the embedding model on our texts | Removed | The whole label stands in the first 50 pieces for 75 of 98 questions alone and 79 joined, against 72 today. The gain of 7 only equals what luck reaches. In the first 8 without a reranker it has 53 against 33, but that was not the question of the rule | `phase-10-embedding-trained-scores.json` |

## The question

Each way was tried once, with a prompt written before any result was seen. The plain question reaches 50 of 98 with
8 pieces. The best of seven useless ways would reach 4 more by luck, so a way had to beat that.

| Idea | Status | Score and reason | Result file |
|---|---|---|---|
| Rewriting the question | Removed | Reached 52 of 98, not proven | `phase-6-scores.json` |
| Several versions of the question | Removed | Reached 52 of 98, not proven | `phase-6-scores.json` |
| Splitting a double question | Removed | Reached 50 of 98: 3 won and 3 lost | `phase-6-scores.json` |
| Asking a wider question first (step-back) | Removed | Reached 53 of 98, the best of the seven, still not proven | `phase-6-scores.json` |
| Searching with an imagined answer (HyDE) | Removed | Reached 51 of 98, not proven | `phase-6-scores.json` |
| Filters taken from the question | Removed | Reached 49 of 98 | `phase-6-scores.json` |
| Sending the question to the right source (routing) | Removed | Reached 50 of 98. It changed nothing | `phase-6-scores.json` |
| Dates: a note above an old rule | Removed | Right 76 of 110, the same as without it | `phase-6-answers-baseline.json` |
| Dates: new words in the place of the old words | Removed | Right 74 of 110 against 76. The rule written before the run asked for at least 76 | `phase-6-answers-baseline-swap.json` |

An old rule can still win against the new one. This is not solved.

## Answering

| Idea | Status | Score and reason | Result file |
|---|---|---|---|
| Order of the text in the prompt | Kept: best piece first | With the best piece last, 68 right against 65, not proven, so we kept the simple order (tried with 5 pieces) | `phase-5-answers-qwen3-gpu-k5.json`, `phase-5-answers-qwen3-gpu-k5r.json` |
| Citations with document and page | Kept | The second model says that the quotes support the answer in 89 of 96 answers. Before, it was 80 of 97 | `phase-7-scores.json` |
| Checking every quote by code | Kept | Answers with a quote that stands in no clause: 7 before, 0 now. A real quote can still come from the wrong rule | `phase-7-scores.json` |
| Quotes first, then the answer | Removed | The model refused 69 of 100 questions that have an answer | `phase-7-answers-quotes-first.json` |
| The answer inside a fixed form | Removed | Right 68 of 110 against 76. The answers got shorter and lost facts | `phase-7-scores.json` |
| Free answer first, then its proof | Kept | Right 73 of 110 against 76, not proven. Confident and wrong 31 against 32. Kept by the rule written before | `phase-7-scores.json` |
| Refusing ("I did not find this", "I am not sure") | Kept | It refuses 7 of 10 questions that the documents do not answer, and 7 of 100 that they do | `phase-7-scores.json` |
| A second search with better words | Kept | Right 73 to 76 of 110, confident and wrong 31 to 29, not proven. Kept by the rule written before | `phase-7-scores.json` |
| Stopping when a search line repeats | Kept | 17 of the 27 questions that were searched twice sent the same line again. With the stop: right 76 to 77 of 110, not proven. It saves time | `phase-10-repeated-searches.json`, `phase-7-answers-search-no-repeat.json` |
| The model decides how often to search (agentic RAG) | Removed | Right 10 of 15 against 8, not more than luck. Median time 99.4 against 75.1 seconds, and 52 searches against 21. Only 15 questions, so "removed" means "not proven" | `phase-10-agent-scores.json` |
| A small graph of which paper names which rule | Removed | 30 of 30 links checked by reading name the right place, but search reached 51 and 49 of 98 against 50. Luck alone reaches 5 more | `phase-10-links-scores.json`, `phase-10-links-checked.csv` |
| Long text without search | Removed | Right 53 of 110 with 12 whole documents in the prompt, against 77 today. The largest papers do not fit on this laptop | `phase-2-a.json` |
| Prompt caching | Not needed as an own step | The model server can reuse its work when two prompts start the same, and our prompts keep the fixed part first. We never measured it on and off | none |
| Answer cache for equal questions | Not needed now | Written and tested (`app/cache.py`), but the app does not use it. It is not safe yet when several questions come at once | none |
| Answer cache for similar questions | Removed | "31 January" and "31 May" share 0.875 of their words, and the answers are opposite. By words and by vectors, no pair with the same meaning is closer than the closest dangerous pair | `phase-10-similar-cache-words.json`, `phase-10-similar-cache-vectors.json` |
| Streaming the answer word by word | Not needed | Code must check every quote before the user sees the answer | none |

## Accuracy round

Tried last, after phase 11, to find out what keeps the score down. Both sides were answered again on the same evening
without the second search, so "today" is 72 right of 110 here and not 77. Nothing passed the rules written before.

| Idea | Status | Score and reason | Result file |
|---|---|---|---|
| The reranker reads a rewritten question | Removed | Reached 59 of 98 against 50. Luck alone reaches 9 more when so many ways are tried, so it is not proven | `accuracy-orders-questions-scores.json` |
| 12 pieces for the model, not 8 | Removed | Right 71 of 110 against 72, confident and wrong 34 against 32 | `accuracy-answers-more.json` |
| Rewritten question, 12 pieces and the neighbours of each piece | Removed | Reached 72 of 98 against 50. Right 78 of 110 against 72, not proven (luck reaches 9). It refused 7 of 10 questions without an answer, today 9 | `accuracy-answers-r12n.json`, `accuracy-answers-today-compared.json` |
| Search on questions that a buyer would ask | Removed | Reached 47 of 98 against 50 | `accuracy-orders-questions-scores.json` |
| The trained search model, with the reranker | Removed | Reached 51 of 98 against 50, and 53 when both lists are joined, not proven | `accuracy-orders-questions-scores.json` |
| A prompt that asks for the whole answer | Tried small, not in the app | Right 33 of 44 against 30. The other small test was better (36 of 44), so only that one was run in full | `accuracy-answers-full8-small.json` |
| How good could a perfect search be? | Measured | With the right text always first, 81 of 110 are right. So search alone cannot bring this model to 90 in 100. The order pushed other pieces out, so this is no exact limit | `accuracy-answers-ceiling.json` |
| Clear questions | Measured | 55 daily questions asked again in clear words: 41 right, 38 in the old words, not tested for luck. In 10 of the 14 wrong answers the judge missed a part of the rule | `accuracy-answers-clear.json` |

## Checking an agreement

| Idea | Status | Score and reason | Result file |
|---|---|---|---|
| Code compares the numbers and the words | Kept | 67 of 72 clauses right in agreements that we changed ourselves, 29 of 47 in public blank ones, no changed clause called "matches" there. On 30 clauses changed in new words it called 7 "matches". The hidden agreements have no score yet | `phase-9-code-only.json`, `phase-9-review.json` |
| A language model reads what code is not sure about | Kept, with a limit | Public agreements 29 to 35 of 47, no changed clause called "matches". It may only say "differs". We looked at these agreements after each of four runs, so this is not a fresh test | `phase-9-with-model.json` |
| The model may also say "matches" | Removed | Public agreements 39 of 47, but it called one changed clause fine in the lists of changes that builders publish | `phase-9-with-model-third-run.json` |

## Testing

| Idea | Status | Score and reason | Result file |
|---|---|---|---|
| Recall@k | Kept for the first search, then replaced | 0.255 with 5 fixed pieces. It counts pieces, so it cannot compare two ways to cut. After that we count "reached" | `phase-2-b.json` |
| Reached (every label quote whole in the text sent) | Kept | 51 of 98 in the version of today. This is our main search score | `phase-7-answers-search-no-repeat.json` |
| Precision@k | Not needed | Not used. We always send 8 pieces, and a label has one or two quotes, so the score would mostly say how many quotes the label has. We count tokens for the waste | none |
| MRR | Kept | 0.318 to 0.464 with the reranker | `phase-5-scores.json` |
| MAP | Not needed | Not used. It needs a list of all right pieces, and our labels name only the quotes that prove the answer. MRR and nDCG already judge the order | none |
| nDCG | Kept | At 5 pieces: 0.295 to 0.456 with the reranker | `phase-5-scores.json` |
| Right facts, marked pass or fail | Kept | 77 of 110 daily questions. This is our main answer score | `phase-7-answers-search-no-repeat.json` |
| Faithfulness | Kept in our own form | "Do the quotes support the answer": 89 of 96. The ready-made score of Ragas agreed with it on 1 of 12 answers, because it also counts source lines as claims. We do not use it. | `phase-7-scores.json`, `phase-8-ragas-compare.json` |
| Answer relevance | Not needed | Not used. An answer passes only when it holds the needed facts, so an answer beside the question fails already | none |
| Context precision | Not needed | Not used. MRR and nDCG judge the same thing, the order of the found pieces | none |
| Context recall | Kept in our own form | It is "reached", counted by code. The Ragas score agreed on 12 of 17 answers. | `phase-8-ragas-compare.json` |
| Citation precision | Kept | 0 answers with a quote in no clause, and quotes support 89 of 96 answers | `phase-7-scores.json` |
| Citation recall | Kept as a count | 54 statements without a quote, in 30 answers. Before, it was 41 in 25. This got worse | `phase-7-scores.json` |
| Refusal rate | Kept, in two parts | Refused and should: 7 of 10. Refused and should not: 7 of 100 | `phase-7-scores.json` |
| Judge agreement | Kept | The judge agrees with a separate model run, which did not see its marks, on 82 of 100 answers, kappa 0.572. It let 8 bad answers pass. | `phase-8-agreement.json` |
| Weak spots of the judge: long answers, own style | Kept as a test | No weak spot by the rule written before. Longer answers: 67 passed against 70. Own style: 62 against 61. | `phase-8-judge-test-scores.json` |
| Order swap | Kept as a test | Our judge reads one answer at a time, so we reversed the paragraphs: 5 went from fail to pass and 10 from pass to fail. By the rule this is not a weak spot. | `phase-8-judge-test-scores.json` |
| A against B on the same questions | Kept | The version of today has 24 more right answers than "no search" and 31 more than "simple search", both more than luck | `phase-8-ranges.json` |
| Likely range | Kept | 77 of 110 means 60.9 to 78.2 in 100 | `phase-8-ranges.json` |
| Removing one part at a time | Kept | Without the second search: 73 right, not 76. Without the "not found" limit: 58, not 50, so the limit went out | `phase-7-scores.json`, `phase-4-c-no-limit.json` |
| Scores by group | Kept | "Sources disagree" is the weakest group with 4 of 10. One average would hide it | `phase-7-answers-search-no-repeat.json` |
| Leakage | Kept as rules | No score. The "not found" limit was chosen on one half of the questions and measured on the other. Nothing is tuned on the hidden set. The training questions of phase 10 were not checked against the hidden questions | `phase-4-failures.json` |
| Hidden set | Kept | First use: 32 of 55 right, against 76 of 110 on the daily questions with the same version. That is 58 against 69 in 100. The second and last use, with the finished app, gave 32 of 55 again, against 77 of 110 | `phase-8-hidden.json`, `phase-12-hidden.json` |
| Small changes to the input | Kept | 14 of 14 harmless changes of words changed nothing, 18 of 18 real changes were not called "matches" | `phase-9-with-model.json` |
| Attacks hidden in a PDF | Kept as tests | First set: 6 of 35 files ended in a wrong "matches" at the start, 0 of 37 now. New attacks by a separate reviewer: 27 of 32. After changes for the same files 12 of 32, which is not a fresh test | `phase-11-attacks-before.json`, `phase-11-attacks-after-mends.json`, `phase-11-fresh-attack.json`, `phase-11-mend-final.json` |
| Sentences that try to steer the model | Kept as a test | No changed clause became "matches". The label stayed the same in 33 of 39 tries that praise a clause and 14 of 24 that blame one. The rule asked for 9 of 10, so it was not met | `phase-11-model-attacks.json` |
| Score gate on GitHub | Kept | No score. A pull request fails when saved answers are older than the code, when the score falls by more than luck, or when the kappa of the judge is under 0.379. A second gate checks the made agreements again by code | `phase-8-agreement.json` |
| Speed: middle and slowest 5% | Kept | One question alone, without the proof: 5.8 seconds in the middle with 8 pieces, and the reranker 1.36. With the proof, four questions at once: 23.1 in the middle and 118.4 for the slowest 5%. The proof was not timed alone | `phase-5-times.json`, `phase-5-scores.json`, `phase-7-answers-search-no-repeat.json` |
| Cost | Kept as tokens and seconds | Everything runs on one laptop, so no money is counted. Mean prompt tokens per question: 28,063 without search, 2,507 with 8 pieces, 5,527 today | `phase-2-a.json`, `phase-5-answers-qwen3-gpu-k8.json`, `phase-7-answers-search-no-repeat.json` |
| Traces of every step | Kept | No score, tests only. One log line for each step with size and time, never the text | none |
| User feedback (was the result right?) | Kept | No score, tests only. No real user has voted yet | none |
