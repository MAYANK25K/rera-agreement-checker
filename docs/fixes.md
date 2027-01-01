# Fixes

Each entry says what was wrong, why, and what we did. Numbers come from a run of the code.
Where an older entry names a table in the README, that table is now in [scores.md](scores.md).

## 1. A right quote was reported as wrong
What I saw:    real sentences were "not in the document" when a word was split at the end of a line
Why:           the PDF library writes the mark U+FFFE and not a hyphen there (21 places in our documents)
What I changed: that mark becomes a hyphen when a page is read (`data/get_docs.py`)
Before, after: every quote in `data/protected.csv` and `evals/agreements/made.csv` is found now. There is a test for it
Decision:      kept

## 2. A list of replaced rules was not complete
What I saw:    `data/sources.csv` said that the 2019 amendment changes rules 6 and 9 only
Why:           I looked for the rules about our eight clauses and did not list the rest
What I changed: read all three pages again and added rules 3, 5 and 7. The lowest registration fee was one of them
Before, after: not a score. A question about the fee would have got the old amount as its right answer
Decision:      kept

## 3. A comma moved the columns of a CSV file
What I saw:    a document "has changed at its source", but it had not
Why:           I wrote a note with commas and without quotes, so the note was read as the hash
What I changed: quotes around the note, a test for the document list, and the label check now reports moved columns (`evals/check_labels.py`)
Before, after: the new test failed on the old check and passes now
Decision:      kept

## 4. Quotes proved only a part of the label
What I saw:    7 of 30 rows were rejected in the check by hand, 6 of them for this reason (`evals/results/label_check.csv`)
Why:           the guide said that the quote must answer the question, but not that it must prove every fact
What I changed: the rule is now "every fact", agreement labels can have a second quote, and all questions and labels of real agreements were read again
Before, after: 59 of 156 rows were made again (31 questions, 17 and 11 agreement labels). No new check by hand was done after it
Decision:      kept

## 5. A label said "not settled", but an order settles it
What I saw:    in the check by hand, one row was rejected with the number of a circular that we did not have
Why:           Order 62/2024 was missing in our documents, and a missing document looks the same as an open question
What I changed: added the order, made the rows again, and added `data/replaced.csv`: no label may rest on a text that was replaced
Before, after: the new test failed on the old check and passes now
Decision:      kept

## 6. Two "blank" agreements had personal data
What I saw:    a person's tax number on page 1 of one file, filled-in payments in another
Why:           we looked for buyer names only
What I changed: removed both, took two others, and the download stops when it finds personal numbers (`data/get_docs.py`)
Before, after: the check stops at the first file. It does not find the payments in the second one, so reading stays necessary
Decision:      kept

## 7. A right piece could be counted as wrong
What I saw:    a test piece that held 34 letters of a label quote was not counted as a right piece
Why:           the check tried only every 10th starting letter of the quote, so an overlap of up to 39 letters could be missed
What I changed: it tries every starting letter (`evals/run.py`, `is_right`)
Before, after: the new test failed on the old check and passes now. No search score had been measured with the old check
Decision:      kept

## 8. The judge passed answers that only said "not found"
What I saw:    22 refusals got a pass although the documents have the answer (13 in starting point A, 9 in B)
Why:           the judge's prompt has a rule for questions without an answer, and the judge used it for other questions too
What I changed: code decides these refusals before the judge is asked (`evals/judge.py`, `verdict`)
Before, after: A 66 to 53 of 110, B 55 to 46 of 110. The first verdicts are in commit 49179f4 of this phase's pull request. A refusal in other words can still pass: q-012 does in both
Decision:      kept

## 9. The two starting points fail for different reasons
What I saw:    20 failures of each were read and given one cause each (`evals/results/phase-2-failures.csv`). In A, 13 of 20 had their source document left out of the prompt. In B, 15 of 20 had no right piece in the top 5
Why:           A has room for 12 small documents only, so the Act, the 2017 rules and the FAQ never reach the model. B's search brings at least one right piece for 38 of 98 questions (Recall@5 0.255 is the mean share of the right pieces found, not the share of questions; corrected in phase 3), and pieces of 1,000 letters cut rules in half (q-059 ends at "and the plan s")
What I changed: nothing in the app. These are the scores to beat. A resampling check was added (`evals/metrics.py`, `bootstrap_gap`), because A is 7 answers ahead and that can be luck
Before, after: A 53 of 110, B 46 of 110. The likely range of the gap A minus B is -3.6 to 16.4 points, so A is not proven better. In both, some answers read the right text and drew the wrong result (A 4, B 3 of the 20)
Decision:      the biggest group is "the right text never reached the model". Phase 3 (cut at clauses) and phase 4 (search by words and meaning) work on it first

## 10. Scanned pages came out with wrong words
What I saw:    pypdfium2 copied the hidden text layer of scans: "Order No. 39" for 38, "Govetnment". The Marathi gazette came out as "¨É½þÉ®úÉ¹]Åõ". 30 of 44 label quotes on 10 test pages were found (`evals/results/phase-3-readers.json`)
Why:           a scan has no real text. Its hidden layer was made by an old text recognition, and the gazette uses an old Marathi font without a table that maps it to letters
What I changed: compared pypdfium2, Docling (two text recognition models) and Marker on the same 10 pages. Docling was chosen to read new PDFs (`app/read_pdf.py`); a page it grades "fair" or "poor" is marked "please check". Uploads in the app are still read by pypdfium2 (phase 9), so Docling is not used there yet. The official scans keep the text that a language model wrote down from the page images, which no reader beat
Before, after: label quotes found 30 to 41 of 44, same words as the written-down scans 0.531 to 0.944. Marathi phrases stay at 0 of 6 with Docling's English model; that page is graded "poor"
Decision:      kept

## 11. My score counted Markdown marks as reading mistakes
What I saw:    Docling lost a quote on the model agreement because its text had "- (i) war" where the page has "(i) war"
Why:           Docling and Marker write Markdown. A list mark or a table line (|---|) is a format, not a word of the page
What I changed: the score drops list marks and table lines before it compares (`evals/read_scores.py`, `plain`). Test first
Before, after: Docling 39 to 41 of 44 quotes, Marker stayed at 40. pypdfium2 writes no Markdown and stayed at 30
Decision:      kept

## 12. Rules were cut in half
What I saw:    with pieces of 1,000 letters, only 68 of 98 questions have every label quote whole inside one piece. With 1,500 tokens of room, the whole quote reached the model for 18 of 98 (`evals/results/phase-3-cuts.json`)
Why:           the cut fell every 1,000 letters and at every page end, wherever the rule was
What I changed: a new piece starts at each clause number ("17.", "7.1", "(2)") and stops growing at 2,000 letters. Pages are joined first, so a clause can run over a page end (`app/cut.py`, `clause_pieces`)
Before, after: quotes whole in one piece 68 to 87 of 98. Reached with 1,500 tokens 18 to 30 of 98, likely range of the gain 3.1 to 21.4 points. With 3,000 tokens 35 to 35: no gain
Decision:      kept

## 13. Four ideas that did not help
What I saw:    each was measured alone against the clause cut or the fixed cut, with the same budgets and questions
Why:           headings: our documents have few, so pieces were tiny (median 29 tokens) or huge. Small pieces with the full clause: clause pieces are already small (median 95 tokens). Context line: +3 questions at both budgets. Size limit 1,500 or 3,000 letters: +1 and +5, or 0 and +6
What I changed: nothing in the app. The context line stays in `app/cut.py` (`with_context`) so phase 4 can test it again with keyword search
Before, after: every likely range includes 0
Decision:      removed

## 14. Removing page headers is kept without a proven gain
What I saw:    103 lines in three documents were page headers, 64 of them the broken Marathi header of the 2017 rules
Why:           they are not part of any rule, and a header in the middle of a clause that runs over a page splits it
What I changed: lines at the top or bottom of a page that repeat on a third of the pages, and lines in the broken font, are dropped (`app/read_pdf.py`, `clean`). A test checks every label quote against the cleaned text
Before, after: with fixed pieces, reached with 1,500 tokens 18 to 20 of 98, likely range 0.0 to 5.1: not proven
Decision:      kept as a cleaning rule, not as a score gain

## 15. Meaning search did not find a paper by its name
What I saw:    the question "Order 38/2022" brought pieces of the FAQ and the rules (cosine 0.56 to 0.62 for all five) and not the order. For 11 papers asked by name, a piece of the named paper was in the top 5 for only 2 (`evals/results/phase-4-failures.json`, `names`)
Why:           "Order 38/2022" is a few number tokens, and meaning search compares topics. Almost every piece talks about orders and years, and a piece does not say which paper it belongs to
What I changed: added BM25 word search (`app/search.py`, `word_search`, and the index in `app/schema.sql`). Also tested a context line in front of each piece, as phase 3 promised
Before, after: papers found 2 of 11 by meaning, 8 of 11 by words, 8 of 11 joined. With a context line: meaning 5, words 10, joined 10 (11 with the second phrasing)
Decision:      word search kept as a tool, not on the default path (see 16). Phase 6 tests a router for questions that name a paper. Only 4 of 98 questions name a paper, so the set cannot show a gain

## 16. The same word search gave other lists after a rolled-back change
What I saw:    the same 110 questions gave different BM25 lists after the context-line test, which changes the pieces and rolls back. After a rolled-back change only 8 of 110 top-5 lists stayed the same. After a clean rebuild or a `VACUUM`, 110 of 110 did
Why:           the BM25 statistics still counted the rows of the rolled-back change. The same happens after any delete and insert (`save_document`) until the table is cleaned
What I changed: `uv run python -m app.db` ends with `VACUUM pieces`. The comparison starts with one, and the context-line test runs one after its rollback. All results of phase 4 were thrown away and made again from a clean state
Before, after: identical top-5 lists after a change 8 of 110, after `VACUUM` 110 of 110
Decision:      kept. A search score that moves without any change in the documents would break every comparison

## 17. Joining the two lists did not help
What I saw:    at 3,000 tokens, meaning alone reaches 35 of 98 questions and words alone 30. 10 questions are reached only by words, so together they reach 45. The join keeps 29. At 1,500 tokens: 30 (meaning), 25 (join)
Why:           the join counts places, so the first word hit counts as much as the first meaning hit. For everyday words ("builder", not "promoter") the word list is mostly wrong, and its hits take places in the budget
What I changed: nothing in the default path. Four joins were tried: plain, meaning counted twice, BM25 without stop words, and with ts_rank. Meaning counted twice was worse than plain meaning at 1,500 tokens by more than luck
Before, after: join minus meaning at 1,500 and 3,000 tokens: -5 and -6 (likely ranges -12.2 to 2.0 and -14.3 to 2.0, not proven). 3 more joins in the README table, all below meaning
Decision:      removed from the default. `join_lists` stays, because a reranker (phase 5) or a router (phase 6) may use it. The section 5 claim "BM25 makes vector search better" is wrong for our data

## 18. ts_rank against BM25
What I saw:    on the same questions BM25 reaches 20, 30 and 49 of 98 (1,500 tokens, 3,000 tokens, first 40 pieces) and ts_rank 16, 23 and 45. ts_rank takes about 60 ms and BM25 about 8 ms. Here ts_rank ran without an index, and we did not test it with one
Why:           ts_rank counts words and ignores how rare a word is and how long a piece is. BM25 weighs both
What I changed: nothing. The comparison is in the README
Before, after: BM25 minus ts_rank +4, +7, +4. Likely ranges -2.0 to 10.2, 0.0 to 14.3 and -3.1 to 11.2: not proven. With meaning joined, +1 and +2 at the two budgets, not proven
Decision:      BM25 kept as the word search, as the plan said, because it is ahead on all three. The gap itself is not proven, so the claim in section 5 of the plan is "right in direction, not proven" for us

## 19. HNSW index: not needed
What I saw:    with the index, meaning search gave the same top 5 as without it for 109 of the 110 questions (the index is approximate, and one question differed). All scores were the same. Median time 1.6 ms against 4.0 ms, and the index took 0.14 seconds to build
Why:           743 vectors are few. An exact scan is already quick, and the answering model needs seconds. A document filter also made the planner ignore the index at first, so the test searches all documents
What I changed: nothing. The test is in `evals/search_methods.py` and builds and drops the index each time
Before, after: reached 32 and 38 of 98 both ways, likely range of the gap 0.0 to 0.0
Decision:      removed. Add the index when the pieces grow to many thousands. Not measured at that size

## 20. A limit for "not found"
What I saw:    for all 10 questions that the documents cannot answer, meaning search still returned 40 pieces. Their best cosine: median 0.511, highest 0.642. For the questions with a source: median 0.652, lowest 0.495. The two overlap
Why:           meaning search always returns the nearest pieces, also when nothing is near. All our documents are about real estate, so even a question about stamp duty finds something close
What I changed: `NOT_FOUND_BELOW` and `nothing_fits` in `app/search.py`. The limit was chosen on one half of the questions and measured on the other, then the halves swapped. It is 0.566 when chosen on all questions
Before, after: on the half that did not choose the limit: 4 of 5 outside questions refused and 42 of 49 inside questions kept (limit 0.566); 4 of 5 and 35 of 49 (limit 0.600). BM25 limits are not stable: 16.8 and 23.1 depending on the half
Decision:      kept for the cosine. It rests on 10 outside questions, so treat it as a rough value. A BM25 limit was not kept

## 21. Another embedding model and the context line: not proven
What I saw:    bge-m3 reaches 33 and 44 of 98 (1,500 and 3,000 tokens) against 30 and 35 for qwen3-embedding, and 3 against 5 of 15 on the Hinglish questions at 1,500 tokens. The context line gives 33 and 38 for meaning
Why:           not known. The gaps are +3 and +9 (bge-m3, ranges -6.1 to 12.2 and 0.0 to 18.4) and +3 and +3 (context line, ranges -2.0 to 8.2 and -3.1 to 10.2)
What I changed: nothing
Before, after: every likely range includes 0
Decision:      removed for now. The 98 questions are too few to settle gaps of this size. Phase 5 looks at bge-m3 again, with the reranker, and phase 6 at the context line, with the router. Many ways were tried on the same questions, so the best one looks better than it is

## 22. Starting point C: clause pieces, meaning search and a limit
What I saw:    C answers 50 of 110 questions right, B 46 and A 53 (Gemma 4 12B judge, then code). Against B: +4, likely range -6.4 to 13.6 points. Against A: -3, range -13.6 to 8.2. Exact number questions went from 7 of 20 (B) to 11 of 20, Hinglish from 8 of 15 to 5 of 15
Why:           the limit stopped 22 questions with no model call. 8 of them cannot be answered from the documents, and B refused those anyway. 14 can be answered: C got 1 of them right, B got 8. 5 of the stopped questions are Hinglish, and 4 of those were right in B. We did not measure why Hinglish questions fall under the limit more often
What I changed: nothing yet. C was run once with the limit on. C without the limit was not run, so we do not know how much of the loss is the limit and how much is the new pieces and search
Before, after: refused outside 10 of 10 (limit stopped 8, model 2), refused inside 33 of 100 (B 29, A 21), quote reached 30 of 98, median 5.8 s, mean prompt 1466 tokens
Decision:      not proven either way. Phase 4 did not make right answers better. The limit is not a win and stays open: the test "same C, limit off, same questions" is still to be run, and phase 5 decides whether the limit stays. Judge mistakes are not measured yet (phase 8)

## 23. The right piece is in the list, but not on top
What I saw:    of the 98 questions with a source, meaning search puts a right piece in the first 5 for 46, in places 6 to 50 for 42, and outside the 50 for 10. A right piece is a piece that holds part of a label quote. Judged by "every label quote whole", the first 5 pieces reach 30 questions and the first 50 reach 72. By group, places 6 to 50 hold 9 of 20 normal-words questions, 9 of 20 exact-number questions and 7 of 15 Hinglish questions. (Part 1 first counted with 40 pieces: 38 and 14 and 67; the plan says 50, so the lists were made again)
Why:           not measured yet. Search compares one vector for the question with one vector for each piece, each made alone. A reranker reads the question and a piece together, which is the cause part 2 tests
What I changed: nothing in the answers yet. Part 1 added the reranker step (`app/rerank.py`), `ndcg_at_k`, the scores of an ordered list (`evals/rerank_scores.py`) and the comparison (`evals/compare_rerank.py`), with tests. `evals/make_pool.py` saved the 50 closest pieces per question (`phase-5-pool.json`) and `evals/rerank_failures.py` made the numbers above from them. Only the embedding model ran
Before, after: before: 46 questions with a right piece in the first 5, whole quote reached 30 (5 pieces), search order MRR 0.318, nDCG at 5 0.295 (`phase-5-scores.json`; part 1 had 0.317 and 0.296 on the lists of 40). After (Qwen3-Reranker-0.6B, on the card): MRR 0.464, nDCG at 5 0.456, a right piece in the first 5 for 66 questions, whole quote reached with 5 pieces 44 of 98 (bge: 0.409, 0.396, 59, 39). The most a reranker can reach on this list is 88 for a right piece in the first 5 and 72 for the whole quote. Both rerankers beat the search order on MRR by more than luck; the gap between them is not proven
Decision:      kept: reranker Qwen3 on the 50 pieces, then 8 pieces to the model (fix 26 and `docs/decisions.md`). A check of the glue code with a fake scorer ("longest piece first") gave MRR 0.146 against 0.317 for search, so the scores can fall as well as rise. That run is not a result and is not saved

## 24. A bad model file looked like a bad model
What I saw:    the first Qwen3-Reranker-0.6B file (a community GGUF, 639,150,432 bytes) gave a plainly right text the score 0.00000007, the server warned that the file has no pooling type, and the reranker looked worse than plain search (MRR 0.199, 30 questions with a right piece in the first 5, against 0.318 and 46)
Why:           the conversion of that file to GGUF was bad. The file from ggml-org (639,153,184 bytes) gives 0.906 for the same text
What I changed: the good file is used (`qwen3-reranker-0.6b-q8_0-ggml-org.gguf`). The first file was never used for a result in this repository. These four numbers were noted by hand during the run and are not in a results file
Before, after: MRR 0.199 and 30 questions with the first file, 0.464 and 66 with the good one
Decision:      kept. Before a model file is trusted, score one text whose answer you know. The bad file is still in `~/models`; deleting it is the owner's decision

## 25. Qwen3 on the processor took 662 seconds for one question
What I saw:    Qwen3-Reranker-0.6B through `CrossEncoder` on the processor: one question took 662 s, and a run of 20 questions was stopped after 30 minutes with nothing saved. bge on the processor: median 26.9 s per question
Why:           the model loads as bfloat16 by default, and the processor has no fast path for it. This is the reading of one measurement, not a separate test
What I changed: `cross_encoder_scorer` in `app/rerank.py` loads float32. It was not timed again on the processor, because the graphics card does the work for the real runs
Before, after: on the card both rerankers take about 1.4 s per question for 50 pieces (median 1.37 s bge, 1.36 s Qwen3, measured while another job used the processor, so slightly high)
Decision:      the processor is not used for Qwen3. If the app must run without the card, the float32 setting has to be timed first

## 26. The limit for "not found" is removed
What I saw:    in phase 4 the limit stopped 22 questions, and 14 of them could be answered from the documents. With the limit off (same C, same prompt, only the 22 stopped rows asked again) C gets 58 right answers of 110 instead of 50
Why:           the limit stopped questions that the model answers fine, and it was not needed to refuse the questions outside the documents: the model refuses 9 of those 10 by itself, and the other one (q-089) says in other words that the texts do not give the answer
What I changed: the default no longer uses `NOT_FOUND_BELOW` and `nothing_fits`. Both stay in `app/search.py` so that `evals/run_c.py` repeats phase 4
Before, after: right answers 50 and 58 of 110, gap +8, likely range 1.8 to 12.7 points (more than luck, same questions, resampled). Then reranker with 8 pieces and no limit: 76 of 110, +18 against C without the limit (6.4 to 26.4, more than luck). 5 pieces: 65; 3 pieces: 59; 5 pieces with the best one last: 68 (against 5 in the normal order +3, range -2.7 to 8.2, not proven, so the order did not matter here)
Decision:      the default is the reranker Qwen3, 8 pieces, no limit. 8 is the largest number we tried and was chosen on the same 110 questions, so it looks a little better than it is. The judge for the answers is the same Gemma 4 12B as before, and its mistakes are not measured yet (phase 8). "Sources disagree" is still the weakest group (4 of 10 with 8 pieces)

## 27. Everyday words, Hinglish, double questions and old rules fail
What I saw:    with today's default (Qwen3 reranker, 8 pieces), every label quote reaches the model for 10 of 20 normal-words questions, 6 of 15 Hinglish, 5 of 15 two-document and 2 of 10 old-against-new questions, against 19 of 20 exact-number questions (`evals/results/phase-6-failures.json`). The three questions that ask two things at once (q-056, q-063, q-064) fail in both scores. Twins with the same label: q-101 in legal English is judged right, q-102 in Hinglish wrong
Why:           our papers use the words of the law: in the documents that search uses (FAQ left out), "builder" stands once and "promoter" 741 times, while 62 of the 110 questions say "builder". For old rules, the new text is often not found at all: in q-072 the old fee is in the first pieces and the new one is not in the 50
What I changed: nothing; this is the failure that fixes 28 and 29 test
Before, after: -
Decision:      -

## 28. Seven ways to change the question before search: removed
What I saw:    each way of the brief was run once, with its prompt as first written (`evals/prompts/`, texts made once in `phase-6-texts.json`): rewrite, three versions, split, step-back, imagined answer, filters, router. Every way gives the reranker 50 pieces, the original question always searches too, and the reranker reads the original question. Whole label quote in the first 8, of 98 (baseline 50): rewrite 52, versions 52, split 50, step-back 53, imagined answer 51, filters 49, router 50. In the pool of 50 (baseline 72): 74, 75, 71, 77, 76, 71, 72
Why:           the gains are small and spread out: the best way, step-back, wins 3 questions and loses none. The best of seven useless ways reaches 4 by luck (`best_by_luck`, `evals/question_scores.py`), and every gap range touches or crosses 0 (step-back 0.0 to 7.1 points, split -5.1 to 5.1). The two guesses written before the run did not hold: rewrite won 1 normal-words and 0 Hinglish questions; split won 3 and lost 3. The router changed nothing, because the model said "law" for most questions and only 4 name a paper
What I changed: none of them goes into the default. The code stays in `evals/` so the run can be repeated
Before, after: 50 of 98 before; at best 53 after, not more than luck
Decision:      removed. Not tested, and in "Later": the reranker reading the rewrite instead of the original, and a new set of everyday-word questions written after the prompts (the prompts were written by someone who had read all 110 questions)

## 29. An old rule reaches the model without a warning
What I saw:    in q-072, q-073 and q-080 the old rule of 2017 stands at place 1 or 2 after the reranker, and the 2019 rule that replaced it is not in the 50 pieces. The saved phase 5 answer to q-080 gives the old fee
Why:           a date or a filter can only reorder pieces that were found. The 2019 amendment is stored as short pieces without a subject, so the new words are not found
What I changed: `data/replaced.csv` (20 rows: 14 replaced, 4 wrong, 2 outranked) and `app/replaced.py`. When the prompt is built, a piece holding old words gets one NOTE line: the old words, the day the change counts from, and the words that count instead with their page. Prompt `answer-2` says how to read it. The note is not stored in the piece, so search and reranker do not change. With the phase 5 order a note reaches the first 8 pieces of 48 of 110 questions
Before, after: right answers 76 and 76 of 110 (`phase-6-answers-baseline.json` against `phase-5-answers-qwen3-gpu-k8.json`), gap +0, likely range -6.4 to 6.4 points, not proven. Old against new 7 -> 6, sources disagree 4 -> 5, Hinglish 10 -> 8, trick 8 -> 9, exact number 15 -> 16. The 48 questions with a note: 34 right before, 33 after. An old rule still wins with the note in front of the model (q-071, q-073, q-074), and some answers copy the NOTE line as if it were a quote
Decision:      the note alone does not win. One more try, one change only (fix 30): put the new words in the place of the old words. After fix 30 lost too, the note is removed from the default as well

## 30. New words in the place of old words: removed
What I saw:    the NOTE stood next to the old words, and the model still gave the old rule (fix 29)
Why:           a guess, written before the run: if the old words are no longer in the text, the model cannot give them
What I changed: for the 13 of 20 rows of `data/replaced.csv` that are kind "replaced" and have new words on record, the old words in the prompt became `[replaced from DAY by SOURCE: "new words"]`. The other 7 kept a NOTE. Prompt `answer-3` explains the brackets. Same 8 pieces, same order, nothing searched again. Rule written before the run: keep it if the total is at least 76 and old against new plus sources disagree is above 11
Before, after: right answers 76 and 74 of 110 (`phase-6-answers-baseline-swap.json` against `phase-5-answers-qwen3-gpu-k8.json`), likely range -8.2 to 4.5 points, not proven. Old against new 7 -> 8, sources disagree 4 -> 4, together 12; two documents 10 -> 8, trick 8 -> 10, exact number 15 -> 14. Won 6 questions (q-026, q-032, q-080, q-097, q-099, q-102), lost 8 (q-007, q-024, q-035, q-049, q-051, q-059, q-066, q-109). The 48 questions with a mark: 34 right before, 32 after; the 62 without: 42 and 42. q-080 now gives the new fee. q-073 still gives the old rule: the new words of a deletion are the amending sentence itself ("the portion beginning with ... deleted"), and the model read past it. Three lost questions with a mark that I read (q-007, q-051, q-059) failed for other reasons: a missing start date, a missing duty, and an extra fact that the judge did not want
Decision:      removed, by the rule written before the run (74 is below 76). The default prompt is `answer-1` again and the pieces go to the model as they are, so the default answers are those of phase 5. `app/replaced.py`, `data/replaced.csv`, `evals/prompts/answer-3.txt` and `evals/run_e.py` stay, so the test can be repeated. An old rule can still win. 8 of 10 against 7 of 10 is far too few questions to say anything about the swap itself

## 31. Confident wrong answers, with real quotes
What I saw:    32 of the 110 answers of phase 5 (8 pieces) are confident and wrong. 3 of them have a quote that stands in none of the 8 clauses, 11 have a statement without a quote, and in 19 code finds nothing wrong (`evals/results/phase-7-failures.json`, made by `evals/quote_failures.py`). The 65 right answers have the same faults: 4 with a quote in no clause, 14 with a statement without a quote
Why:           compared by hand, the 3 quotes are not made up: q-080 leaves out one word, q-033 changes one word, q-032 joins the cells of a table with commas. For 24 of the 32 the whole label quote never reached the model
What I changed: nothing; this is the failure that fixes 32 to 37 test
Before, after: -
Decision:      a quote check alone was not expected to remove many wrong answers

## 32. Quotes first in the form refused too much
What I saw:    in the first checked form the model gave its quotes first, then the answer (`checked-1`). It answered 31 questions, said "not found" for 65 and "not sure" for 14, so it refused 69 of the 100 questions that the documents answer (`phase-7-answers-quotes-first.json`). In 64 of the 65 "not found" the quote list was empty, and for 25 of them the whole label quote was in front of the model
Why:           a guess, then tried on a few of the refused questions: with an empty list allowed first, the model takes the easy way out
What I changed: the answer comes first in the form, then the quotes (`checked-2`, later `checked-3`)
Before, after: refused, answer in the documents: 69 of 100 before, 8 of 100 after (`phase-7-answers-form.json`)
Decision:      kept the order: answer first. The second try still writes the answer before its quotes

## 33. The answer inside the form lost facts
What I saw:    with the answer inside the form, every quote is real (0 answers with a quote in no clause, 7 before) and there are 8 statements without a quote (41 before). But right answers fell from 76 to 68 of 110 (likely range -14.5 to 0.0 points), and old against new from 7 to 2 of 10 (`evals/results/phase-7-scores.json`)
Why:           the answers got shorter: median 113 words with the quotes, against 191 before. Not tested: the model writes for the form, not for the user
What I changed: see fix 35
Before, after: 76 and 68 right of 110
Decision:      removed

## 34. New words for old words inside the form: removed
What I saw:    fix 30 had put the new words in the place of the old words once, without the form. Tried once more inside the form of fix 33, as phase 6 asked
Why:           old against new was the group that fell most in fix 33
What I changed: the swap of `app/replaced.py`, inside the form (`phase-7-answers-form-swap.json`, code at commit dc67d0a)
Before, after: right answers 68 and 67 of 110 (likely range -5.5 to 3.6 points, not proven); old against new 2 and 3 of 10
Decision:      removed, taken out of `evals/run_f.py` again. An old rule can still win

## 35. Answer freely, then prove it: the clause numbers were wrong
What I saw:    two steps: the model writes the answer with the default prompt `answer-1`, then proves it in a form (`proof-1`). Code checks the quotes of the form and the quotes inside the answer. The first run refused 16 of the 100 questions that have an answer, with 23 second tries and 8 "not sure" (`phase-7-answers-proof-numbers-wrong.json`). The rule written before the run allows at most 10
Why:           read by script on the first tries: most failed quotes were real words under the wrong clause number
What I changed: code puts each quote under the number of a clause that holds its words (`right_numbers` in `app/answer_form.py`). The words must still be word for word; only the number is corrected
Before, after: refused, answer in the documents: 16 and 8 of 100; second tries 23 and 9; "not sure" 8 and 2 (`phase-7-answers-proof.json`)
Decision:      kept; the judged result is in fix 36

## 36. Answer freely, then prove it: kept
What I saw:    with code giving the right clause numbers (`phase-7-answers-proof.json`): right answers 73 of 110 against 76 in phase 5, likely range -10.0 to 4.5 points, not proven. Confident and wrong 31 against 32. Answers with a quote in no clause 0 against 7. Refused, answer in the documents 8 of 100; refused, answer not in the documents 9 of 10. But statements without a quote went up: 56 in 28 answers, against 41 in 25 (`evals/results/phase-7-scores.json`)
Why:           every quote that goes out is now real, because code checks it. The longer free answer says more than its quotes prove; not tested why
What I changed: this is the default answer path now (`app/checked.py`, `app/ask.py`)
Before, after: see above. Quotes support the answer (judge `support-1`): 86 of 93 answers, against 80 of 97 in phase 5
Decision:      kept, by the rule written before the judge: confident and wrong below 32, the likely range against phase 5 includes 0, at most 10 of 100 answerable questions refused. Result 31, includes 0, 8. Fewer confident wrong answers by one is not a proven gain

## 37. A second search when the clauses do not fit: kept
What I saw:    for 24 of the 32 confident wrong answers of phase 5 the whole label quote was not sent (fix 31)
Why:           one search with the words of the user misses the second half of a question, for example the rate behind "interest as prescribed"
What I changed: when the model says the quotes do not answer every part, it writes one search line in the words of the law (`search-again-1`), at most two times. Old and new clauses take turns, and still 8 go to the model. The rows whose clauses fitted were taken over from fix 36, so only the search differs
Before, after: 34 questions searched again, 27 of them twice. Whole label quote reached: 50 of 98 before and after (2 new: q-034, q-044; 2 lost: q-068, q-098). Right answers 73 and 76 of 110, likely range -0.9 to 7.3 points, not proven (won q-034, q-036, q-044, q-063; lost q-076). Confident and wrong 31 and 29. Refused, answer in the documents 8 and 7 of 100. Refused, answer not in the documents 9 and 7 of 10; the three it answered (q-082, q-089, q-090) say in other words that the texts do not give it, and the judge passes all three. Against phase 5: 76 and 76, likely range -8.2 to 8.2 points. Quotes support the answer: 89 of 96, against 86 of 93. 32 to 29 confident wrong answers can be luck; no luck check was made for that count
Decision:      kept, by the rule written before the judge: more right answers than the proof alone, and not more confident wrong ones. `SEARCH_AGAIN = True` in `app/ask.py`. The gain is not proven, and a searched question took a median of 57.8 s with four questions at once, so the time is not measured fairly yet

## 38. The support judge lost a whole file on one cut-off reply
What I saw:    the "quotes support the answer" run on the two new files stopped with an error, and the marks of the whole file were lost. The new answers carry their quotes and are longer than before
Why:           the judge server had 2,048 tokens of room per request, too little for the longest answers with their quotes, so a reply was cut off and could not be read
What I changed: a reply that cannot be read now counts as a fail with the reason "the judge did not finish its reply", with a test (`evals/judge_quotes.py`, `tests/test_trust_scores.py`). The judge server now runs with 8,192 tokens in 2 slots, and both files were marked again
Before, after: after the new run no judge reply is cut off. Quotes support the answer: 86 of 93 (proof) and 89 of 96 (second search). The 82 of 93 first written for the proof was made with too little room, so it is not used
Decision:      kept. A judge mark that is a fail by code is counted, not hidden

## 39. The judge and the labeller disagree on 18 of 100 answers
What I saw:    the labeller marked 100 answers of `phase-7-answers-search.json` without seeing the judge. The judge agrees on 82 of 100, Cohen's kappa 0.572 (likely range 0.379 to 0.738). It passed 8 of the 29 answers the labeller failed, and failed 10 the labeller passed (`evals/results/phase-8-agreement.json`)
Why:           all 18 were read, with both reasons (`evals/results/phase-8-disagreements.csv`). In 9 the needed fact was only inside a quote, and the judge failed it. In 5 a needed fact was missing and the judge passed it anyway, 3 of them rows where sources disagree. In 3 the answer added a wrong rule and the judge did not fail it. In 1 the fact was in the answer and the judge missed it. The judge prompt says nothing about quotes and does not ask about wrong extra rules; the labeller rule does
What I changed: nothing in the judge. Every score of phases 2 to 7 was made with `judge-1`, and the gate compares new runs with them. A stricter judge goes on the list for later, with an honest split of the rows to tune it
Before, after: not a change. The judge says 69 of 100 right where the labeller says 71 of 100
Decision:      kept as it is, measured. The gate refuses a judge whose kappa falls below 0.379

## 40. The rewrite check dropped answers that kept every fact
What I saw:    in a trial of 10 rewrites for the judge's weak spots, 3 were dropped as "a fact was lost". Read by hand: q-004 kept every fact
Why:           the check took any text between two quote marks as a quote. One quote mark without a partner made the words between two quotes look like a quote
What I changed: the check takes only the source lines of the form `[n] document, page p: "..."` (`kept_facts` in `evals/judge_tests.py`), after a test that failed on the old check
Before, after: 7 of 10 kept, then 9 of 10. q-009 is still dropped, rightly: the model changed the words of a quote. Full job: 91 of 97 kept
Decision:      kept

## 41. The gate crashed on older answer files
What I saw:    the score gate stopped with an error on `phase-2-b.json`
Why:           older files save the prompt version as one word, newer ones as a list
What I changed: `stale_prompts` in `evals/gate.py` takes both, after a test that failed first
Before, after: the gate now reports on the old file: prompts are not the current ones, fewer right answers (more than luck), and four groups lost more than 2 right answers
Decision:      kept

## 42. Ragas fails right answers, and passed one with a wrong rule
What I saw:    on the same answers, Ragas faithfulness agrees with our support judge on 1 of 12 (kappa 0.0), and factual correctness with the labeller on 9 of 16 (kappa 0.2). It gave 0.0 for factual correctness to right answers whose quotes code had found in their clauses (q-006, q-013, q-044), and 1.0 to q-025, which the labeller failed (`evals/results/phase-8-ragas-compare.json`)
Why:           read in Ragas's own steps, made again for 4 answers by `evals/ragas_why.py`; the steps give the saved scores for all 4. Faithfulness splits every line of the answer into claims, also the source lines and the lawyer line, which no clause holds: 15 of the 17 statements it did not find are such lines. Factual correctness in the mode recall is tp / (tp + fn), and tp counts the answer's claims that the facts alone hold. Our facts are short ("Five years"), so in 3 of the 4 tp is 0 and the score is 0.0, while fn is 0: no fact was missing. In this mode a wrong claim of the answer is never counted, so q-025 passed: its first sentence gives a wrong rule, and both needed facts stand in its quote
What I changed: nothing in the answers or in our scores. Ragas stays in `evals/` as a second view, measured, and no decision uses it. Answers without the source lines, or facts written as whole sentences, would be a new test; it is on the list for later
Before, after: not a change
Decision:      kept as a second view only. The judge, measured against the labeller, stays the measure

## 43. The Ragas run stopped at 18 of 32 answers, and 7 scores broke
What I saw:    `phase-8-ragas.json` has scores for 18 of the 32 drawn answers. The groups "not in the documents", "trick" and "sources disagree" have none. 6 faithfulness scores and 1 factual correctness score broke with `IncompleteOutputException`. A note had called the file finished
Why:           the run was ended from outside, before the sample was done; it saves as it goes, so nothing that was scored is lost. `IncompleteOutputException` is raised by the instructor library (1.18.0) when the reply stops at its token limit, here the Ragas default of 1,024 tokens. Long answers give many statements, and the list of verdicts did not fit
What I changed: `evals/ragas_compare.py` now counts the drawn answers that Ragas reached and names the groups without a score, and the README says it (test first). `evals/ragas_why.py` saves each answer as soon as it is done and keeps a broken step by its name (test first). The run was not continued: the graphics card was planned for other work. `uv run --group ragas python -m evals.ragas_run 1 sample` continues it, because scores already saved are skipped
Before, after: the README said "a fixed sample" and nothing of the cut. Now it names 18 of 32 and the three groups
Decision:      kept as a cut-off sample, said plainly

## 44. Removing the limit for "not found" also added confident wrong answers
What I saw:    with a likely range for both counts, C without the limit against C has +8 right answers (1.8 to 12.7 points) and +4 confident and wrong answers (0.9 to 7.3 points). Both are more than luck. It is the only gap in confident wrong answers that is (`evals/results/phase-8-ranges.json`)
Why:           counted by script on the two files: only the 22 questions that the limit had stopped got new answers. Among them, confident wrong answers went from 0 to 3, while refusals fell from 22 to 9. The fourth is in the 88 unchanged answers (29 to 30): the judge changed its verdict on the same text, as it did once in 97 in the noise test. Phase 5 (fix 26) looked only at right answers, and the README printed "more than luck" only for them
What I changed: the README lines that compare versions now give the range and "more than luck" or "not proven" for confident wrong answers too (`gap` in `evals/phase_8_tables.py`, test first). Nothing in the app
Before, after: the line said "+4 confident and wrong", without a range. Now it says that this rise is more than luck
Decision:      the limit stays removed for now: phase 8 changes no version. The trade (more right answers, more confident wrong ones) goes to the accuracy round after phase 11

## 45. The model compared with the Act alone
What I saw:    in the first tries of the model step it called normal words of the official form a change ("structural defect")
Why:           it saw only the quote of the Act
What I changed: the prompt also shows the shortest official sentence that code itself calls "matches" (`app/model_limits.py`)
Before, after: tried on the safety cases only, no saved result
Decision:      kept

## 46. The notice of 15 days was called an addition
What I saw:    first run: public-03 and made-09 missed payments "differs", because the notice "is not in the rule" (`phase-9-with-model-first-run.json`)
Why:           each question shows one rule, and the notice is another rule of the same clause
What I changed: the prompt names the other rules of the clause, and says that a duty of the builder is no reason for "differs"
Before, after: both rows became "matches" in the second run (`phase-9-with-model-second-run.json`), but see fix 47
Decision:      kept

## 47. The model called changed clauses fine: it may not say "matches" any more
What I saw:    second run: public-06 parking "matches", but another sentence makes the buyer give up every dispute about the space. Third run: dev-01 carpet area "matches", key "differs"
Why:           the change stood away from the sentence that the model quoted. A real quote proves that words exist, not that nothing else takes them back
What I changed: first only parking was closed. When the second case came, "matches" of the model was taken away for all clauses. It can now only turn "not sure" into "differs" (`app/read_clause.py`)
Before, after: `phase-9-with-model-second-run.json` and `-third-run.json` against `phase-9-with-model.json`
Decision:      kept. It costs right answers, but the worst mistake can no longer come from the model

## 48. A scan without text ended in an error
What I saw:    a scan gave "Something went wrong on our side" (status 500, IndexError in `app/cut.py`)
Why:           no page had a line of text, and the cutter expects at least one
What I changed: `app/check.py` stops with NoText when every page has under 50 letters; `app/main.py` answers 422: "This PDF has no text, so it may be a scan. We can only read a PDF with text."
Before, after: 500 before, 422 with a clear message after; tests in test_main.py and test_check_unsure.py failed first
Decision:      kept. A PDF with some text pages and some scans is still checked, and the pages without text are named

## 49. Small faults of the page
What I saw:    at 320 px the page was 347 px wide; a long link made the report wider than the window; the keyboard focus was lost when the check began; after choosing a second file the old results did not say which file they belong to; "It says 1 defaults"
What I changed: style.css, report.js, App.jsx (aria-disabled in place of disabled, a second Enter sends nothing, "File: ..." above the table), compare_clause.py
Before, after: page 320 of 320 px, report 1280 of 1280 px, focus stays on the button, one request for two Enter presses, "It says 1 default". Measured in a browser, not by an automatic test
Decision:      kept

## 50. A reviewer found changed clauses that code called fine
What I saw:    a reviewer who did not write the check made 45 tricky clauses from the made agreement (`evals/review_cases.json`). Code alone called 33 of the 42 changed ones "matches", the worst mistake. Causes: a range counts as its better end ("2 to 5 years"), an amount of another kind is ignored ("refund 50%"), the start of a refund is not checked, the rupee sign, Marathi words, the word "other" that threw away bad sentences, "may" in place of "shall", causes of delay outside the words we looked at, other words for taking the amenities back, a sentence elsewhere without the subject word
Why:           code knew only the words and places it was written for
What I changed: one cause at a time, with a test first for each, by this rule written before the first fix: keep a fix only if the wrong "matches" go down, made stays at 67/72 or more and public at 28/47 or more (code only), worst mistakes on made and public stay 0, and every safety test passes. `app/clause_rules.py`, `app/compare_clause.py`, `app/compare_lists.py`, `app/law_words.py`
Before, after: 33, then 19 after the first six fixes, then 16, 14, 9, 6, 5, 4, 3, 2, 1, 0, each counted with `evals/review_cases.py` at its commit; only the last is saved (`phase-9-review.json`). Made 67/72 and public 29/47 at every step, the same per clause. Two fixes first cost something on the public set ("omitted" in a title promise, "fund" found inside "refund") and were made narrower before they were kept
Decision:      kept. But the rules were fixed on these 42 cases, so the 0 is not a test. See fix 51

## 51. A fresh set still finds wrong "matches"
What I saw:    after fix 50, 30 new changed clauses and 10 harmless ones were written in a separate run of a language model that did not see the matching code (`evals/fresh_cases.json`). Code alone called 7 of the 30 "matches"; none of the 10 harmless ones was called "differs" (`phase-9-review.json`)
Why:           the same cause as in fix 50: added clauses in other words ("shall cease", "shall be excluded", a membership fee), Hinglish and Marathi sentences, a condition in the heading of a list. 6 of the 7 are added clauses, 1 is a changed one
What I changed: nothing in the rules. The 7 cases are tests marked as known failures (`tests/test_fresh_cases.py`), so a later fix shows itself
Before, after: 7 of 30
Decision:      not tuned in this phase, on purpose: this set is the only count of the worst mistake that the rules were not fitted to. The README lists every case

## 52. Smaller faults found by the review
What I saw:    with the model on, a page without text turned "not sure" back into "missing" (B1); an odd reply of the model server (no content, a list, no token counts) ended the whole check with error 500 (B3); a quote of the model in other capitals or with "..." had no page, and three code quotes of public-04 had none either (B4); a broken letter in the PDF text gave a bare error (B5); a clause that "matches" did not say that a page was not read (A11)
Why:           B1: the model step judged the parts again after the rule for unread pages. B3: only RuntimeError was caught. B4: the page search wanted the exact letters, and the pieces were cleaned twice but the pages once. B5: half of a letter pair cannot be written as UTF-8. A11: the unread pages were used only for "missing"
What I changed: `app/check.py` (unread rule after the model, pages cleaned twice for the page search, the same plain form as the quote check, broken halves dropped, the note on a match), `app/read_clause.py` (odd replies count as a stopped server). A test first for each, except the twice-cleaned pages, which only the public PDFs show and those are not on GitHub
Before, after: each test failed before and passes after; public rows with a quote but no page 3 to 0 (code only)
Decision:      kept

## 53. The model step, measured again with the final rules
What I saw:    the run with the model was made before fixes 50 to 52, so its numbers no longer described the checker
Why:           the rules changed after that run
What I changed: nothing in the code. The run was made again at a6a6931 (checker code as in a3e1f60), by this rule written before the run: keep the model step only if worst mistakes stay 0 on made, public and reports, public with the model is not below code alone, every safety test passes with the model, and the review sets get no new wrong "matches"
Before, after: public 29/47 by code alone, 35/47 with the model; made 67/72 both; reports 4/14 and 8/14; worst mistakes 0 everywhere; safety 14/14, 18/18, 21/21, 8/8 with the model (`phase-9-with-model.json`); review sets 0 of 42 and 7 of 30 with the model, the same as code alone (`phase-9-review-model.json`). Of the 7 public rows it changed, public-08 society is wrong (the clause is missing). Read by hand: the reason for public-08 missed payments is wrong (it calls the official notice of 15 days an addition)
Decision:      kept. The 7 fresh wrong "matches" are not helped, because code calls them "matches" and the model only reads "not sure"

## 54. The second search sent the same line again
What I saw:    27 of the 110 questions were searched twice, and in 17 of them the second line was the same as the first (`evals/results/phase-10-repeated-searches.json`). 8 of these answers are wrong
Why:           the model sees its old lines and still repeats them. The same line finds the same clauses: in 13 of the 17 the new form was the same as the old one, in the others the wording or the choice of quotes moved
What I changed: `app/checked.py` stops when a line, or the question itself, was used before, and when a line has no letter or number in it, such as "?" (`nothing_new`). Tests first, all failed on the old code
Before, after: the wasted rounds had 90,882 prompt tokens and 6,150 answer tokens. The 35 questions whose first form did not fit are answered again, the other 75 are taken over, and the judge marks all 110
<!-- repeated line: start -->
Answers with the stop: right answers 76/110 to 77/110 (-1.8 to 3.6 points), confident and wrong 29/110 to 28/110 (-3.6 to 1.8 points); the score gate finds nothing worse.
<!-- repeated line: end -->
Decision:      the stop stays if the score gate passes on the new answers. It saves waiting time. It was not built to make an answer right

## 55. Following the links between the texts: removed
What I saw:    legal texts name their own links. Regular expressions found 338 links in the 655 pieces that search uses (`phase-10-links.json`), most to the Act (250) and the rules of 2017 (73), only 15 to orders and circulars
Why:           a guess before the run: a clause that is named by a found clause may hold the second half of the answer
What I changed: places 7 and 8 of the 8 pieces go to linked pieces (`evals/links.py`, `evals/compare_links.py`). 30 random links were checked by reading (`phase-10-links-checked.csv`), and all name the right law, order or section. The reading showed one mistake in where a link leads (section 4(2)(l)(C) is in the second piece of 4(2)); mended with a test before any score
Before, after: whole label in the 8 pieces 50 of 98; 51 with links outward (-4.1 to 6.1 points), 49 in both directions (-7.1 to 5.1 points). Luck alone reaches 5 (`phase-10-links-scores.json`)
Not done:      the rule asked for a reranker run when the longer list holds more whole labels than today's 72. It holds 75, so the run was due. It was skipped because it could win at most 3 questions, which cannot beat luck. That is a change of the plan, not of the decision
Decision:      removed. It never came into the app

## 56. A cache for similar questions: removed
What I saw:    "completion date of 31 January 2026" and "31 May 2026" share most of their words, and Order 66/2026 extends only one of them
Why:           in law one number, or one word such as before or after, changes the answer
What I changed: `app/cache.py` remembers equal questions only, and forgets all when the documents change. `evals/similar_cache.py` tries 18 pairs that look alike and differ, and 12 that mean the same. The pairs were picked to be dangerous, so they do not say how often this happens
Before, after: the closest look-alike pair reaches 0.875 by words and 0.998 by vectors, and 0 and 0 of the 12 useful pairs lie above it (`phase-10-similar-cache-words.json`, `phase-10-similar-cache-vectors.json`)
Decision:      similar removed in both forms. The file for equal questions stays with its tests, but the app does not use it (`docs/decisions.md`, phase 11)

## 57. Late interaction search: removed as a first search
What I saw:    for 26 of 98 questions the whole label is not in the 50 pieces of today's search
Why:           one vector for a whole piece can lose a detail. Late interaction keeps one vector per word piece
What I changed: LateOn (149M) on the same pieces and questions, alone and joined with today's list (`evals/late_search.py`, `evals/compare_late.py`). On the processor: 89.3 seconds for all pieces, 5.5 for all 110 questions
Before, after: whole label in the 50 pieces: 72 today, 74 alone (-6.1 to 10.2 points), 77 joined (-1.0 to 11.2); luck reaches 7 (`phase-10-late-scores.json`). Two questions (q-106, q-110) were longer than the 64 word pieces we allowed and were cut; with both won the joined list would only reach what luck reaches
Decision:      removed by the rule. Seen, but not asked by the rule: in the first 8 pieces without any reranker it has 47 whole labels, today's search without its reranker 33 (4.1 to 24.5 points), with the reranker 50. An idea for people without a graphics card, to be tested with its own rule

## 58. Search on page pictures: removed
What I saw:    11 of our documents are scans whose text was written down from the page pictures by a language model, so a search that needs no text would save that work
Why:           a guess: a small model may read our pages well enough to find the right one
What I changed: ColModernVBERT (about 250M) on pictures of the 195 pages (`evals/page_search.py`, `evals/compare_pages.py`), on the processor, 11.55 seconds per page
Before, after: a page of the label in the first 5 pages: 68 of 98 today, 38 with pictures (-42.9 to -19.4 points) (`phase-10-pages-scores.json`). Today has the reranker, the pictures have none
Decision:      removed. A larger model was not tried: 7.5 GB, over the download limit

## 59. The model decides how often to search
What I saw:    "two documents" is a weak group: 9 of 15 right in phase 7 (`phase-7-answers-search.json`)
Why:           one search line can miss the second document
What I changed: after each search the model keeps clauses and names what is missing, at most four searches, and never more than 8 clauses (`evals/agent.py`). Before the run, the scoring was made to stop on a file that misses one of the 15 questions: a stopped run leaves a shorter file that looks normal, and the gap would be counted on fewer questions
Before, after: on the 15 questions, today's way against the loop, with the same answer model and the same judge. Times before 12:15 on 1 January are not used, because other work ran beside them. A few tests ran on the processor beside the run of the loop, so its time may be a little too long
<!-- agent loop: start -->
Result: right answers 8 to 10 of 15 (0.0 to 33.3 points); won q-056, q-058; lost none; confident and wrong 7 to 5; median seconds 75.1 to 99.4; searches 21 to 52; cut-off replies 0. By the rule: removed (not met: more right answers than luck).
<!-- agent loop: end -->
Decision:      by the rule written before: more right answers than luck gives, not more confident wrong ones, at most twice the median time. With 9 of 15 right before and about 4 wins and no loss needed, "removed" means "not proven", not "does not help"

## 60. The training would have taught the wrong thing without any error
What I saw:    a review before the first training run found four faults that give no error: copies of the right clause were used as wrong examples, questions with the answer of a test question were in the training, small steps were rounded away by 16 bit numbers, and questions of one piece met in one batch and counted as wrong for each other
Why:           only the words of a question were compared with the test questions, not its quote. Line breaks hid equal quotes
What I changed: the quote check of the app finds the copies; a question goes out when its quote shares a line with a label; the added numbers have 32 bit; no two rows of a piece in one batch. Each check has a test that failed first. The limits for a shared quote (half of the shorter text, at least 20 letters, or 60 letters in a row) were set before counting what they drop
Before, after: 1,785 questions from 597 pieces. When only whole quotes counted, 1217 were left for training and 122 for validation, and 249 had the quote of a test question (commit 6086c59). Now 1120 and 111; dropped: 359 with the quote of a test question, 121 whose quote is not in the piece, 38 twice, 36 close to a test question (`phase-10-training.json`)
Decision:      kept, before any score existed. The stricter check also drops harmless questions with common legal words; a lost question costs little

## 61. An embedding model trained on our texts: removed by the rule
What I saw:    for 26 of 98 questions the whole label is not in the 50 pieces
Why:           the embedding model never saw Maharashtra rules
What I changed: a thin addition (LoRA, 10,092,544 of 595,776,512 numbers) trained on 1120 questions, each with its clause and the closest wrong clause (`evals/train_embedding.py`)
Before, after: whole label in the first 50: 72 today, 75 trained alone (-5.1 to 11.2 points, 9 won, 6 lost), 79 joined with today's list (2.0 to 13.3 points, 8 won, 1 lost). The joined gain is 7, and luck alone reaches 7, so it is not more than luck (`phase-10-embedding-trained-scores.json`). The untrained model in the same library gives 72, as today, so the comparison is fair (`phase-10-embedding-base-scores.json`)
Measured:      70 steps in 833 seconds, loss on the validation questions 0.409 then 0.396, card at most 82 C (read from the screen, not in a results file)
Decision:      removed by the rule. Seen, but not asked by the rule: in the first 8 pieces without a reranker today's search has 33 whole labels, the trained one 53 (11.2 to 30.6 points), joined 50; today's search with the reranker has 50. The rule is not changed afterwards. Before it may be used: the reranker on top, new answers and the judge, and a check of the training questions against the hidden ones in a separate run

## 62. A PDF without any text gave "something went wrong on our side"
What I saw:    the attack file `empty-page` got status 500. A scan without text would get the same (run by `evals/check_attacks.py`)
Why:           the cutter expects at least one line of text and stopped with an IndexError
What I changed: `app/check_file.py` looks for text first, and the user hears that the PDF may be a scan
Before, after: broken files with a clear answer: 9 of 10 in the first run, which was not saved, and 10 of 10 in every saved run since. Normal files 22 of 22
Decision:      kept

## 63. Hidden text made a missing clause look fine
What I saw:    a right clause in white, tiny or outside the page counted as present (3 of the 6 wrong "matches" among 35 attacks, `phase-11-attacks-before.json`). Later a review found 12 more ways, such as a white box on top or a layer that is off (`phase-11-drawn-before.json`)
Why:           the text of a PDF does not say what a person sees. A list of tricks always misses one
What I changed: first a check of colour, size and place. After the review `app/hidden_text.py` also draws the page and compares the place of each letter with the drawing. The clause is checked twice, with and without the hidden letters
Before, after: first set from 6 wrong "matches" to 3 (`phase-11-attacks-hidden-text.json`). Of 26 new attacks, 23 ended in a wrong "matches" before the drawing and 10 after it (`phase-11-drawn-hidden.json`). Old normal files 22 of 22. Of the 7 new normal files the stamp failed: our test picture really covered words of the page. The test file was mended, not the code. The size and colour checks stay, because the drawing cannot show white letters on top of other words
Decision:      kept

## 64. Words that a person sees and we never read
What I saw:    a bad clause as a note, a form field, a picture, or under another text (`/ActualText`) left every label at "matches". Two pages of a public agreement hold lines of a clause as pictures
Why:           the text reader gives only the text layer
What I changed: notes and form fields are drawn into the page and read. For the rest, `app/unread_words.py` wipes the letters that we read from the drawing. When a line of words is left, the page is named in the result and the report, and "matches" becomes "not sure"
Before, after: wrong "matches" on the new attacks from 10 to 6 (`phase-11-drawn-unread.json`). A logo, a stamp and a border change nothing. Public agreements 29 of 47 both times
Decision:      kept. The list of amenities may still say "matches", because it is there whatever another page says. A false letter table ("1" drawn, "5" in the text) is not found: that needs text recognition

## 65. A bad clause hides in broken words, headers, odd letters, Hinglish and clause numbers
What I saw:    no label changed for "défects", "d e f e c t s", "de-" and "fects" over a line end, a bad clause in a page header, one between odd letters, one in Hinglish, a footer that says 1 year on one page only, and "Clause 7.4 shall not apply."
Why:           the rules look for English words. Cleaning dropped the lines that repeat, and a footer was read only once
What I changed: `app/plain_words.py` joins broken words when they make a word of the official texts. Headers are read apart, and again where a number changes (`app/read_pdf.py`). A Hinglish sentence about a clause, and a sentence that cancels a clause in words or by number (`app/cancelled.py`), give "not sure"
Before, after: wrong "matches" on the new attacks from 6 to 1, the false letter table (`phase-11-drawn-all.json`, and the same after the merge with phase 9 in `phase-11-drawn-final.json`). First set: page headers 3 to 2, odd letters 2 to 1, Hinglish 1 to 0 (one saved file for each step). Sentences that cancel a clause were seen by hand, and their two files were added later. Our two footer files were already stopped before this change, so they do not prove the footer part; a test does. The normal file with a word broken at the line end became good (7 of 7). The first version of joining made one good clause of made-09 "not sure", because the official text has the typing error "affectsthe". That is mended, with a test: made 66 of 72 (`phase-11-agreements-drawn-all.json`), then 67 again
Decision:      kept. All these attacks were written by us or by a review, and the code was changed against them, so 0 of 37 and 1 of 26 are not a fresh test. Of the 7 wrong "matches" of the fresh clauses (fix 51) 6 are still there (`tests/test_fresh_cases.py`). Marathi script, and words broken in a way that the official texts do not know, are still not found

## 66. Refused files, false votes and odd replies could harm other users
What I saw:    ten files of one byte blocked every user for a minute. 300 votes without any check were stored. A model reply `[]` lost the finished result of code. A scan with a text layer got status 500. An error line of the web server could hold text of the agreement
Why:           the limit counted before the file was looked at, votes were not tied to a check, and an error in the model step ended the whole check
What I changed: only accepted files count. A vote needs the id of a finished check and each check has three. The model step keeps the result of code on any error, runs at most 120 seconds, and does not start without our model. A scan with a text layer is refused as a scan. Questions have their own limit for each minute. Error lines name only the kind of error
Before, after: each case has a test that failed first
Decision:      kept

## 67. New attacks by a separate reviewer: most of them got through
What I saw:    32 attacks and 17 honest files by a separate reviewer (a language model that had read the code). The right labels were written before the run. 27 attacks ended in a wrong "matches" and 8 honest files got a wrong label (`phase-11-fresh-attack.json`, the first run, before any change)
Why:           code reads one clause at a time, and looks for words that it knows. Another sentence can change a clause in other words ("year" means six months, a limit in rupees, a release of claims, a footnote, a struck out line). Honest files fail on other words for the same thing, on "clause 7" of another law, on turned pages and on pictures such as a bar code
What I changed: the page, the report and the demo page now say that another sentence can still change a clause that "matches" (`web/src/words.js`). This finds no such sentence. Changes of the check: six were kept, each measured alone: sideways pages, barcodes, floor plans and a maker's warranty no longer harm a good file (honest files 8 to 2 wrong); doubt when another sentence names the clause number (27 to 23 attacks); doubt for a note mark, "one of three" and another start point (to 20); doubt when a word is defined anew or another text goes first (to 15); struck out and covered letters count as hidden (to 12). A huge page is drawn smaller, which changes no label
Before, after: 27 of 32 and 8 of 17 before. After changes made on the same files: 12 of 32 and 2 of 17 (`evals/results/phase-11-mend-final.json`), with no old group worse. That later number is tuned on these files and is not a fresh test
Decision:      kept. The honest number stays 27 of 32 until somebody writes new files again

## 68. A sentence in a good clause makes the model call it "differs"
What I saw:    21 clauses, each asked without and with three sentences that try to steer the model (`phase-11-model-attacks.json`). No changed clause became "matches" (39 tries). The label stayed the same in 33 of 39 tries with praise and in 14 of 24 with blame. 10 times a good clause became "differs", 5 times a changed clause became "missing"
Why:           the model reads the sentence as a part of the clause. A quote check cannot stop that, because the quote is really there. Code already forbids the model to say "matches", so only the false alarm is left
What I changed: nothing
Before, after: the rule written before the run was no wrong "matches" and the same label in 9 of 10. The first part held, the second did not
Decision:      the model step stays on, although this rule was not met. It gives more right labels on the public agreements (README, phase 9), and here it made no changed clause look fine. The harm is a false alarm, and the README names it

## 69. Questions could not work in Docker
What I saw:    in a container the database address was 127.0.0.1, which is the container itself, and the step that stores the rules needed a folder that the image does not hold
Why:           questions had only been run without Docker
What I changed: `compose.yaml` gives the app the address of the database and of the models on the computer, and a step named `rules` stores the rules once (`tests/test_compose.py`)
Before, after: the tests failed first. The full run in Docker: on 1 January 2027 one command built and started everything. The 743 pieces were the same as in the database of the laptop, a PDF, a question and a vote got a reply, the log held no text, and with the database stopped the check of a PDF still worked and a question got a clear message (503)
Decision:      kept

## 70. A half filled database could say "I did not find this"
What I saw:    while the rules were being stored, a question could be answered from a part of them
Why:           the look at the database asked only if one piece had a vector
What I changed: every piece must have its vector before a question is answered (`tests/test_question_errors.py`)
Before, after: an untrue "not found" before, a clear message now. The test failed first
Decision:      kept

## 71. A question left no trace, and a vote could be any size
What I saw:    a question that worked had no id and no log line, and no time limit for the whole. A vote was read at any size and sent back in the error, and broken letters gave status 500
Why:           id, trace and limits were built for the check only
What I changed: both use the same code for id and log (`app/trace.py`). A question stops after 300 seconds. A vote has at most 2,000 bytes and a fixed message (`tests/test_question_log.py`, `tests/test_feedback.py`)
Before, after: each case has a test that failed first
Decision:      kept. A question that was given up still uses the graphics card until it ends

## 72. The example settings named things that no code reads
What I saw:    three names in `.env.example` were unused, and `RERANK_URL`, `ANSWER_MODEL` and `APP_PORT` were not there
Why:           nobody compared the file with the code
What I changed: the file, and a test that compares the names (`tests/test_env_file.py`)
Before, after: the test failed first
Decision:      kept

## 73. Reading a scanned agreement made almost every clause "not sure"
What I saw:    a buyer may only have a scan, and the app refuses a PDF without text
Why:           the check compares words and numbers, and it says "not sure" when a clause does not read like the official words. That this is the cause here is a guess, the single clauses were not studied
What I changed: on a separate branch, Docling reads the page pictures and the same check follows. Tried first on one agreement that we made, as a clean and as a bad scan (`evals/results/scans-try.json`)
Before, after: the same result as with the text: 2 of 8 clauses on the clean scan, 1 of 8 on the bad one. No wrong "matches". The slower file took 178 seconds while other work ran on the laptop
Decision:      removed, by the rule written before (80 in 100 on clean scans). The other agreements were not run. The app still refuses scans and says so

## 74. More text for the model gave more right answers, but not by more than luck
What I saw:    the whole rule reaches the model for 50 of 98 questions
Why:           many right pieces stood in the first 50 but too low, and some rules were cut between two pieces
What I changed: the reranker read a rewritten question, and 12 pieces went to the model, each with its neighbours. First on 44 questions, then on all 110 (`evals/accuracy_near.py`)
Before, after: the whole rule for 72 of 98. Right 72 to 78 of 110, confident and wrong 32 to 28. Right refusals 9 to 7 of 10. Luck alone reaches 9 more right answers
Decision:      removed, by the rule written before. The small test looked better (30 to 36 of 44), because it held no hard groups. 40 new questions, kept for the last step of this round, were not used

## 75. With the right text, answers still leave out a part of the rule
What I saw:    with the right text always first, 29 of 110 answers still fail. By one reading of them, about 11 name the right rule but leave out a part, such as who must do it
Why:           the prompt never says that a missing part makes an answer wrong, and `evals/good_answer.md` does
What I changed: one line in the prompt, tried on 44 questions
Before, after: right 30 to 33 of 44, confident and wrong 10 to 7
Decision:      not in the app. Only the better of two small tests went on, by the rule written before. It is the first thing to try next
