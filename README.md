# RERA Agreement Checker

This tool helps flat buyers, brokers and lawyers in Maharashtra check an agreement for sale.
It will compare the protected clauses with the official MahaRERA rules and quote both texts.
It will also answer questions about the rules, with exact quotes, or say "I did not find this".

It is not legal advice. A lawyer must confirm every result.

Status: the official documents and the first test agreements are ready. The checker is not built yet.

- `data/sources.csv`: the official documents, with date, link and what each one replaces
- `data/protected.csv`: the eight clauses we check, each with its official sentence
- `evals/good_answer.md`: what counts as a good answer
- `evals/agreements/`: test agreements with their answer key
- `docs/decisions.md` and `docs/fixes.md`: why we chose what, and what went wrong

Run the tests with `uv sync` and `uv run pytest`.
Download the official PDFs with `uv run python -m data.get_docs`.

Source of all rules: Maharashtra Real Estate Regulatory Authority, https://www.maharera.maharashtra.gov.in
