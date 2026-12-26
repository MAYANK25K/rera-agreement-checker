# RERA Agreement Checker

This tool helps flat buyers, brokers and lawyers in Maharashtra check an agreement for sale.
It will compare the protected clauses with the official MahaRERA rules and quote both texts.
It will also answer questions about the rules, with exact quotes, or say "I did not find this".

It is not legal advice. A lawyer must confirm every result.

Status: the official documents and the test cases are ready. Two simple ways to answer questions are
measured, so every later change has a score to beat. PDF readers and ways to cut the text are compared,
and the documents are stored in PostgreSQL in pieces cut at clause numbers. The agreement checker is not built yet.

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

A second model from another maker (Gemma 4 12B) judges each answer pass or fail against the facts in the label.
Code decides first when an answer says "I did not find this" although the documents have the answer.

<!-- starting points: start -->
| Score | A: no search | B: simple search |
|---|---|---|
| Right answers (judge, then code) | 53/110 | 46/110 |
| Said 'I did not find this' when the answer is not there | 9/10 | 10/10 |
| Said 'I did not find this' when the answer is there | 21/100 | 29/100 |
| Median seconds per question | 6.3 | 5.8 |
| Slowest 5 in 100, seconds | 15.4 | 11.2 |
| Mean prompt tokens | 28063 | 1392 |
| Recall@5: mean share of the right pieces in the top 5 | - | 0.255 |
| Questions with at least one right piece in the top 5 | - | 38/98 |
| MRR (search only) | - | 0.255 |

| Group | A | B |
|---|---|---|
| exact number | 5/20 | 7/20 |
| normal words | 6/20 | 5/20 |
| hinglish | 8/15 | 8/15 |
| two documents | 8/15 | 6/15 |
| old against new | 5/10 | 4/10 |
| not in the documents | 10/10 | 10/10 |
| trick | 8/10 | 6/10 |
| sources disagree | 3/10 | 0/10 |

A has 7 more right answers than B. The likely range from resampling the questions is -3.6 to 16.4 points, so the gap is not proven.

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
gets one more test in phase 4, together with keyword search.

## What is not good yet

- The judge makes mistakes both ways. Some failures that we read had all needed facts ("judge too strict" above). q-012 refuses in other words and still passes in both. Nobody has measured the judge against the labels yet (phase 8).
- A cannot see the Act, the 2017 rules or the FAQ, and most of its failures come from that.
- Search is now the biggest wall. Clause pieces hold the whole quote for most questions, but the search brings it
  to the model for only about a third of them (phase 4).
- With 3,000 tokens, clause pieces are no better than fixed pieces. The gain is real only when the room is small.
- We did not measure right answers with the new pieces. The cut was chosen by the quotes that reach the model.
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
- `docs/decisions.md` and `docs/fixes.md`: why we chose what, and what went wrong
- `docs/design.md`: pictures of how the parts fit

Run the tests with `uv sync` and `uv run pytest`. Start the database first with `docker compose up -d db`;
without it the database tests are skipped.
Download the official PDFs with `uv run python -m data.get_docs`. Store their pieces with `uv run python -m app.db`.
To read new PDFs with Docling, install its group once: `uv sync --group read`.

Source of all rules: Maharashtra Real Estate Regulatory Authority, https://www.maharera.maharashtra.gov.in
