"""Gives each found piece its neighbours from the same document, glued into one text.

evals/accuracy_answers.py uses it when KEEP ends with "near". The cut can fall inside a sentence or
between a rule and its exception, and then no single piece holds the whole answer. Pieces that touch
become one text, which stands at the place of its best piece.
"""


def whole_pages(run):
    """One piece from a run of neighbours. It keeps the id of the piece that search put first."""
    first, last = run[0], run[-1]
    text = "\n".join(piece["text"] for piece in run)
    return first | {"text": text, "last_page": last.get("last_page", last["page"])}


def with_neighbours(found, by_id):
    """found: piece ids, best first. by_id: all searched pieces, in the order of the documents."""
    ids = list(by_id)
    place = {piece_id: n for n, piece_id in enumerate(ids)}
    wanted = {m for i in found for m in (place[i] - 1, place[i], place[i] + 1)}
    wanted = sorted(
        m for m in wanted if 0 <= m < len(ids) and any(near(by_id, ids, m, place[i]) for i in found)
    )
    runs = []
    for m in wanted:
        touches = runs and runs[-1][-1] == m - 1
        if touches and by_id[ids[m]]["doc"] == by_id[ids[m - 1]]["doc"]:
            runs[-1].append(m)
        else:
            runs.append([m])
    rank = {place[i]: n for n, i in reversed(list(enumerate(found)))}
    best = [min((rank[m], m) for m in run if m in rank) for run in runs]
    glued = [
        (n, whole_pages([by_id[ids[m]] for m in run]) | {"id": ids[m_best]})
        for run, (n, m_best) in zip(runs, best, strict=True)
    ]
    return [piece for _, piece in sorted(glued, key=lambda pair: pair[0])]


def near(by_id, ids, m, centre):
    return abs(m - centre) <= 1 and by_id[ids[m]]["doc"] == by_id[ids[centre]]["doc"]
