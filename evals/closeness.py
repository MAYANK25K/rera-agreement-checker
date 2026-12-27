"""How close two questions are, counted from their words alone, without a model.

evals/similar_cache.py uses it to show the danger of a cache for similar questions, and
evals/training_data.py uses it to keep training questions away from the test questions.
"""

MARKS = ".,;:?!()[]\"'"
# Words that every question has. Without them "What is the ... for the ..." makes strangers look close.
SMALL = {
    "a",
    "an",
    "and",
    "are",
    "be",
    "by",
    "can",
    "do",
    "does",
    "for",
    "from",
    "has",
    "have",
    "how",
    "i",
    "in",
    "is",
    "it",
    "my",
    "of",
    "on",
    "or",
    "the",
    "to",
    "what",
    "when",
    "which",
    "who",
    "with",
}


def words(text):
    # split() and strip(), because \w cuts the vowel signs out of Hindi words.
    found = {word.strip(MARKS) for word in text.lower().split()}
    return found - {""}


def share_of_words(a, b):
    """Common words as a share of all words of the two texts, from 0 to 1."""
    one, other = words(a), words(b)
    return len(one & other) / len(one | other) if one | other else 0.0


def topic_overlap(a, b):
    """Common words as a share of the shorter text, without the small words. A question that repeats
    a test question and adds a sentence still scores high here."""
    one, other = words(a) - SMALL, words(b) - SMALL
    return len(one & other) / min(len(one), len(other)) if one and other else 0.0
