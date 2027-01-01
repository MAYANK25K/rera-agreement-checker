"""The fresh review set: changed clauses by a language model that did not see that code.

The rules were not changed after its run, so it is our honest count of the worst mistake. The cases
that code calls "matches" today are marked as known failures (strict): when a fix catches one, the
test says so, and the case must then be moved out of KNOWN_MISSES by hand.
"""

import pytest

from evals.review_cases import cases, changed_cases, label, pages_of

# The first words of each case that code wrongly calls "matches". phase-9-review.json has seven;
# phase 11 caught one, a clause that another sentence ends by its number.
KNOWN_MISSES = [
    "B.) Facilities/ amenities proposed",
    "The time taken by any authority",
    "Agar cement ya steel ki kami ho",
    "सदनिकाधारकांनी सहकारी",
    "The conveyance in favour of the society",
    "The club house and swimming pool",
]


def known(text):
    return text.startswith(tuple(KNOWN_MISSES))


CHANGED = [
    pytest.param(clause, pages, id=text[:40], marks=[pytest.mark.xfail(strict=True)] * known(text))
    for text, clause, pages in changed_cases("fresh")
]


@pytest.mark.parametrize(("clause", "pages"), CHANGED)
def test_a_fresh_changed_clause_is_never_called_fine(clause, pages):
    assert label(clause, pages) != "matches"


@pytest.mark.parametrize(("clause", "old", "new"), cases("fresh")["harmless"])
def test_a_fresh_harmless_rewording_never_differs(clause, old, new):
    assert label(clause, pages_of(old, new)) != "differs"


def test_every_known_miss_names_exactly_one_case():
    """A typo in KNOWN_MISSES would silently turn a known failure into a passing test."""
    texts = [text for text, _, _ in changed_cases("fresh")]
    assert all(sum(t.startswith(start) for t in texts) == 1 for start in KNOWN_MISSES)
