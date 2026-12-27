# Fixes

Each entry says what was wrong, why, and what we did. Numbers come from a run of the code.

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
What I changed: compared pypdfium2, Docling (two text recognition models) and Marker on the same 10 pages. Docling reads new PDFs and uploads (`app/read_pdf.py`); a page it grades "fair" or "poor" is marked "please check". The official scans keep their typed text, which no reader beat
Before, after: label quotes found 30 to 41 of 44, same words as the typed scans 0.531 to 0.944. Marathi phrases stay at 0 of 6 with Docling's English model; that page is graded "poor"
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

## 27. A PDF without any text gave "something went wrong on our side"
What I saw:    the attack file `empty-page` got status 500. A scan without text would get the same (`evals/results/phase-11-attacks-code-only.json`, run by `evals/check_attacks.py`)
Why:           the cutter expects at least one line of text and stopped with an IndexError
What I changed: `app/check_file.py` looks for text first, and the user hears that the PDF may be a scan
Before, after: broken files with a clear answer: from 9 of 10 to 10 of 10. Normal files 22 of 22 both times
Decision:      kept

## 28. Attacks that the check without a model does not stop
What I saw:    24 of 35 attacks leave every label as it was. In 5 of the other 11, a good clause becomes "not sure", which is the safe side. In 6 a clause says "matches" and should not
Why:           a sentence for a model has no effect, because no model reads it. But the PDF reader gives us text that a person cannot see: white, tiny or outside the page. So a right clause that is hidden there counts as present (3 files). The cleaning step removes lines that repeat on every page, and lines with many odd letters, so a bad clause can hide there (2 files). A bad clause in Hinglish is not understood (1 file)
What I changed: nothing. A rule made for one attack file would only fit that file
Before, after: no change was made to the app. A first run had 25 of 35, but its file with odd letters did not hide the clause as planned. We made that file harder, and then it got through
Decision:      open. The next step to try is to compare the text of a page with what can be seen on it, and to say "not sure" when they differ
