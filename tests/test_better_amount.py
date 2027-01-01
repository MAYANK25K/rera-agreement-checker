"""Tests for the words that the page shows beside "Matches" when an amount is not the rule's own.

pytest runs it. Two months instead of three is fine for the buyer, but "2 months, as the rule" would
say that the rule is two months.
"""

from app.compare_clause import judge_amount

LIMIT = {"limit": ("most", (3, "months")), "start": "occupancy certificate"}


def words(months):
    text = (
        f"The Promoter shall, within {months} months from the occupancy certificate, transfer it."
    )
    return judge_amount(text, LIMIT)


def test_the_same_amount_is_as_the_rule():
    assert words(3) == ("matches", "It says 3 months, as the rule.")


def test_a_better_amount_names_the_rule_too():
    assert words(2) == (
        "matches",
        "It says 2 months. The rule says 3 months, so this is better for you.",
    )
