"""The fixed form of an answer: its fields, what code can prove wrong in it, and how it is printed.

app/checked.py calls it. The model writes the answer, then the quotes with their clause numbers, and
says whether the clauses fit the question. A form with one unproven quote may not go out.
"""

from app.quotes import quote_problem, source_of

LAWYER = "This is not legal advice. A lawyer must confirm."


def schema(name, fields):
    # The model writes the fields in this order. All are required, so code never meets a gap.
    body = {"type": "object", "properties": fields, "required": list(fields)}
    return {"type": "json_schema", "json_schema": {"name": name, "schema": body}}


def form_schema(clause_count):
    """The answer comes first. With the quotes first, the model left them empty and then said
    "not found" for 55 of 100 questions that the documents answer (docs/fixes.md)."""
    number = {"type": "integer", "minimum": 1, "maximum": clause_count}
    quote = schema("quote", {"clause": number, "quote": {"type": "string"}})
    return schema(
        "answer",
        {
            "answer": {"type": "string"},
            "quotes": {"type": "array", "maxItems": 4, "items": quote["json_schema"]["schema"]},
            "clauses_fit": {"type": "boolean"},
            "not_found": {"type": "boolean"},
        },
    )


def problems(reply, clauses, rows):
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
        elif not source_of(words, clauses[number - 1], rows):
            why = quote_problem(words, clauses[number - 1]["text"])
            found.append(f'- Quote from clause {number}: "{words}": {why}.')
    return found


def answer_text(reply, clauses, rows):
    """The answer with every quote under it, each with the document and page that code found."""
    lines = [
        f'[{q["clause"]}] {source_of(q["quote"], clauses[q["clause"] - 1], rows)}: "{q["quote"]}"'
        for q in reply["quotes"]
    ]
    return "\n\n".join([reply["answer"].strip(), "\n".join(lines), LAWYER])
