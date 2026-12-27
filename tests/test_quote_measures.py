"""Tests for the counts on saved answers: which clause a quote names, and statements without a quote.

pytest runs it. The answers have the forms that the model really wrote in phase 5.
"""

from app.cited import cited_quotes
from evals.quote_measures import answer_facts, bare_statements, count_answers

A = "the promoter shall repair every defect without further charge"
B = "the allottee shall pay interest for every month of delay"
TEXTS = [
    {"doc": "act-2016", "page": 15, "text": f"14. (3) {A}."},
    {"doc": "act-2016", "page": 16, "text": f"19. (7) {B}."},
]


def test_the_clause_number_may_stand_before_or_after_the_quote():
    assert cited_quotes(f'He must repair. "{A}" [1]') == [(1, A)]
    assert cited_quotes(f'- Text [2] states: "{B}"\n- Text [1] states: "{A}"') == [(2, B), (1, A)]
    assert cited_quotes(f'[1] "{A}"\n[2] "{B}"') == [(1, A), (2, B)]


def test_a_quote_without_a_number_in_its_paragraph_names_no_clause():
    assert cited_quotes(f'See [2].\n\nThe rule states: "{A}"') == [(None, A)]


def test_a_statement_needs_a_proven_quote_or_its_number():
    text = (
        f'He must repair it for free.\n\n[1] "{A}"\n\nThe buyer may also stop all payments at once.'
    )
    assert bare_statements(text, TEXTS, []) == ["The buyer may also stop all payments at once"]
    backed = (
        f'He must repair it for free [1].\n\n[1] "{A}"\n\nNo charge is allowed for the work [1].'
    )
    assert bare_statements(backed, TEXTS, []) == []


def test_the_first_statement_is_bare_when_nothing_is_proven():
    text = 'He must repair it within two years. [1] "the promoter shall repair within two years"'
    assert bare_statements(text, TEXTS, []) == ["He must repair it within two years"]


def test_introductions_and_the_lawyer_line_are_not_statements():
    text = f'He must repair it for free.\n\nThis is based on the following rules:\n[1] "{A}"\n\n'
    text += "This is not legal advice. A lawyer must confirm."
    assert bare_statements(text, TEXTS, []) == []


def row(answer, **more):
    return {"id": "q-1", "group": "trick", "answer": answer, "refused": False} | more


def test_a_quote_is_right_in_another_clause_or_in_none():
    text = f'It is free [1]. [1] "{A}"\n[1] "{B}"\n[2] "the buyer may keep the whole flat for ever"'
    facts = answer_facts(row(text), TEXTS, [])
    assert [q["place"] for q in facts["quotes"]] == [
        "in its clause",
        "in another clause",
        "in no clause",
    ]


def test_the_counts_leave_out_refusals():
    rows = [
        answer_facts(row(f'It is free. [1] "{A}"'), TEXTS, []),
        answer_facts(row("I did not find this.", refused=True), TEXTS, []),
    ]
    counts = count_answers(rows)
    assert counts["answers"] == 1
    assert counts["quotes"] == {"in its clause": 1}
    assert counts["answers_with_a_statement_without_a_quote"] == 0


def test_a_quote_inside_a_quote_does_not_cut_the_outer_one():
    outer = 'the promoter shall repair every "defect" without further charge'
    assert cited_quotes(f'[1] "{outer}" and he pays.') == [(1, outer)]


def test_a_copied_note_counts_by_the_quotes_inside_it():
    note = f'"NOTE, OLD WORDS: "{A}" Instead from 2019-06-06, rules page 5: "{B}""'
    assert cited_quotes(f"[1] {note}") == [(1, A), (1, B)]


def test_a_quote_that_never_ends_spoils_only_its_paragraph():
    assert cited_quotes(f'He said "no.\n\n[1] "{A}"') == [(1, A)]
