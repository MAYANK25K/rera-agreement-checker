"""The fixed form of an answer: its fields, what code can prove wrong in it, and how it is printed.

app/checked.py calls it. The model gives the quotes with their clause numbers that prove its answer,
and says whether the clauses fit the question. A form with one unproven quote may not go out.
"""

from app.cited import cited_quotes
from app.quotes import quote_problem, source_of

LAWYER = "This is not legal advice. A lawyer must confirm."


def schema(name, fields):
    # The model writes the fields in this order. All are required, so code never meets a gap.
    body = {"type": "object", "properties": fields, "required": list(fields)}
    return {"type": "json_schema", "json_schema": {"name": name, "schema": body}}


def form_schema(clause_count, whole=False):
    """The proof of an answer that is already written. `whole` is for the second try: then the
    model writes the answer again, and it comes first (quotes first made it refuse too much)."""
    number = {"type": "integer", "minimum": 1, "maximum": clause_count}
    quote = schema("quote", {"clause": number, "quote": {"type": "string"}})
    quotes = {"type": "array", "maxItems": 5, "items": quote["json_schema"]["schema"]}
    fields = {"quotes": quotes, "clauses_fit": {"type": "boolean"}}
    if whole:
        fields = {"answer": {"type": "string"}} | fields | {"not_found": {"type": "boolean"}}
    return schema("answer", fields)


def right_numbers(reply, clauses):
    """The form with each quote under the number of a clause that really holds it. The model often
    copies the words right and gives the wrong number, and code can see where the words stand."""

    def place(quote):
        named = [n for n in [quote["clause"]] if 1 <= n <= len(clauses)]
        for number in [*named, *range(1, len(clauses) + 1)]:
            if source_of(quote["quote"], clauses[number - 1], ()):
                return quote | {"clause": number}
        return quote

    return reply and reply | {"quotes": [place(quote) for quote in reply["quotes"]]}


def problems(reply, clauses):
    """What code can prove wrong in a form, one line each. An empty list means it may go out."""
    if reply is None:
        return ["- The form was cut off. Use fewer and shorter quotes."]
    if reply["not_found"]:
        return []
    found = []
    if not reply["quotes"] or not reply["answer"].strip():
        found.append("- A quote or the answer is missing.")
    for quote in reply["quotes"]:
        number, words = quote["clause"], quote["quote"]
        if not 1 <= number <= len(clauses):
            found.append(f"- There is no clause {number}.")
        elif not source_of(words, clauses[number - 1], ()):
            why = quote_problem(words, clauses[number - 1]["text"])
            found.append(f'- Quote from clause {number}: "{words}": {why}.')
    # A quote inside the answer text is read by the user too, so it must be real as well.
    for _, words in cited_quotes(reply["answer"]):
        if not any(source_of(words, clause, ()) for clause in clauses):
            found.append(f'- Quote in the answer: "{words}": not word for word in any text.')
    return found


def answer_text(reply, clauses):
    """The answer with every quote under it, each with the document and page that code found."""
    lines = [
        f'[{q["clause"]}] {source_of(q["quote"], clauses[q["clause"] - 1], ())}: "{q["quote"]}"'
        for q in reply["quotes"]
    ]
    # The written answer often ends with the lawyer line already. It must stand once, at the end.
    text = reply["answer"].replace(LAWYER, "").strip()
    return "\n\n".join([text, "\n".join(lines), LAWYER])
