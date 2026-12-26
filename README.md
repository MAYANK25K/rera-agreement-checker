# RERA Agreement Checker

This tool helps flat buyers, brokers and lawyers in Maharashtra check an agreement for sale.
It will compare the protected clauses with the official MahaRERA rules and quote both texts.
It will also answer questions about the rules, with exact quotes, or say "I did not find this".

It is not legal advice. A lawyer must confirm every result.

Status: the official documents and the test cases are ready. The checker is not built yet.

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

## What is not good yet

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
