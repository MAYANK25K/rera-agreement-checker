# RERA Agreement Checker

This tool helps flat buyers, brokers and lawyers in Maharashtra check an agreement for sale.
It will compare the protected clauses with the official MahaRERA rules and quote both texts.
It will also answer questions about the rules, with exact quotes, or say "I did not find this".

It is not legal advice. A lawyer must confirm every result.

Status: the official documents and the test cases are ready. Two simple ways to answer questions are
measured, so every later change has a score to beat. The agreement checker is not built yet.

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
| Recall@5 (search only) | - | 0.255 |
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

## What is not good yet

- The judge makes mistakes both ways. Some failures that we read had all needed facts ("judge too strict" above). q-012 refuses in other words and still passes in both. Nobody has measured the judge against the labels yet (phase 8).
- A cannot see the Act, the 2017 rules or the FAQ, and most of its failures come from that. B's search misses the right piece for most questions.
- Pieces of 1,000 letters cut rules in half: one found piece ends at "and the plan s" just before the fact the answer needed.

- After the repair, nobody has checked the labels by hand again. The hidden labels were not repaired.
- We have 17 official papers. The official list has more, and one missing order already caused a wrong label.
- Scanned orders were typed once and have had no second reader.
- No open test agreement is a redevelopment project.

## Files

- `data/sources.csv`: the official documents, with date, link and what each one replaces
- `data/protected.csv`: the eight clauses we check, each with its official sentence
- `evals/good_answer.md`: what counts as a good answer
- `evals/questions.csv` and `evals/agreements/`: the test cases
- `docs/decisions.md` and `docs/fixes.md`: why we chose what, and what went wrong

Run the tests with `uv sync` and `uv run pytest`.
Download the official PDFs with `uv run python -m data.get_docs`.

Source of all rules: Maharashtra Real Estate Regulatory Authority, https://www.maharera.maharashtra.gov.in
