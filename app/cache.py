"""Remembers answers in memory, so an equal question is not worked out twice.

The page that asks the questions may wrap app/ask.py with cached(). Only the same words count as the
same question. A close question is never answered from here: "within 30 days" and "within 45 days"
look alike and are not (evals/similar_cache.py). A change of the documents empties it.
"""

from collections import OrderedDict

# One answer is a few thousand letters, so this stays in the size of some megabytes.
MOST = 500


def plain(question):
    """Capitals, extra spaces and the mark at the end do not make another question. All else does,
    also a comma or a percent sign, because "1.5%" and "15%" must stay apart."""
    return " ".join(question.lower().split()).rstrip(" .?!")


def cached(answer, version, most=MOST):
    """answer(question) with a memory. version() names the state of the documents, for example their
    hashes. Questions stay in memory only: a user may write a name into one, so no file is made."""
    memory, seen = OrderedDict(), [None]

    def ask(question):
        now = version()
        if seen[0] != now:
            memory.clear()
            seen[0] = now
        key = plain(question)
        if key not in memory:
            memory[key] = answer(question)
            if len(memory) > most:
                memory.popitem(last=False)
        memory.move_to_end(key)
        return memory[key]

    return ask
