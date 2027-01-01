"""Makes the score table of the demo page: every main score next to its weak spot.

evals/demo_page.py calls it. All numbers are read from evals/results/; the words around them are
fixed. A file that is not there yet gives "Not saved yet", so a missing test is never hidden.
Set CHECKS to the newest result file of evals/check_with_model.py.
"""

from evals.check_labels import read_rows
from evals.demo_questions import ANSWERS
from evals.phase_7_tables import RESULTS, count, load

CHECKS = "phase-9-with-model.json"
FRESH = "phase-11-fresh-attack.json"
NOT_YET = "Not saved yet"
ONLINE = "Public blank agreements, by code alone"  # web/demo/main.js looks for this name


def score(name, value, weak):
    return {"name": name, "score": value, "weak": weak}


def changed_clauses(scores):
    """How many clauses of the answer key are changed or missing, so where "Matches" is dangerous."""
    groups = scores["right_by_expected"]
    return sum(int(groups[key].split("/")[1]) for key in ("differs", "missing") if key in groups)


def worst_score(sets):
    changed = sum(map(changed_clauses, sets))
    return score(
        "Worst mistake: 'Matches' for a changed or missing clause",
        f"{sum(scores['worst_mistakes'] for scores in sets)}/{changed}",
        "Lower is better here. This is a small test, so it does not prove that the mistake "
        "cannot happen.",
    )


def agreement_scores(checks):
    sets = made, public, lists = [checks[n]["with_model"] for n in ("made", "public", "reports")]
    fine, all_fine = public["right_by_expected"]["matches"].split("/")
    made_weak = "They all come from one official form, so they are easier than real ones. "
    public_weak = f"Only {fine} of the {all_fine} clauses that are fine got 'Matches'. "
    lists_weak = f"Only {len(checks['reports']['seconds'])} lists, and they are not written like "
    return [
        score(
            "Agreements that we changed ourselves",
            made["right"],
            f"{made_weak}{made['not_sure']} clauses got 'Not sure'.",
        ),
        score(
            "Public blank agreements",
            public["right"],
            f"{public_weak}{public['not_sure']} got 'Not sure', so the buyer must read those alone.",
        ),
        score(
            ONLINE,
            checks["public"]["code_only"]["right"],
            "This is the check of this page. It has no language model, so it is right less often.",
        ),
        score(
            "Lists of builders about their own changes",
            lists["right"],
            lists_weak + "an agreement, so the check is not made for them.",
        ),
        worst_score(sets),
    ]


def fresh_scores(fresh):
    """The first run of new attacks, before any change for them. Nothing is shown without the file."""
    if not fresh:
        return []
    bad = {kind: sum(not r["ok"] for r in fresh[kind].values()) for kind in ("attacks", "honest")}
    attacks, honest = len(fresh["attacks"]), len(fresh["honest"])
    weak = f"{bad['attacks']} ended in a wrong 'Matches' for a changed clause. "
    weak += f"{bad['honest']} of {honest} honest files got a wrong label. This was the first run."
    name = "New attacks by a separate reviewer"
    return [score(name, f"{attacks - bad['attacks']}/{attacks}", weak)]


def weakest_group(groups):
    def share(group):
        right, total = map(int, groups[group].split("/"))
        return right / total

    name = min(groups, key=share)
    return f"{name}, {groups[name]}"


def question_scores(saved, ranges):
    totals = saved["totals"]
    wrong = sum(not row["verdict"]["pass"] and not row["refused"] for row in saved["rows"])
    weak = f"{wrong} answers were wrong or not complete, and it did not refuse. "
    weak += f"Weakest group: {weakest_group(totals['right_by_group'])}."
    if ranges:
        low, high = ranges["versions"][ANSWERS]["right"]["range"]
        weak += f" With other questions the score could be {low} to {high} in 100."
    return [
        score("Questions about the rules", totals["right"], weak),
        score(
            "Refused when the documents have no answer",
            totals["refused_outside_documents"],
            f"It also refused {count(totals['refused_inside_documents'])} questions that the "
            "documents do answer.",
        ),
    ]


def hidden_score(hidden):
    if not hidden:
        return score("Hidden questions", NOT_YET, "Questions that we never saw while building.")
    weak = f"We never saw these while building. {hidden['confident_and_wrong']} answers were wrong "
    return score("Hidden questions", hidden["right"], weak + "or not complete.")


def judge_score(agreement):
    name = "The model that marks the answers"
    if not agreement:
        return score(name, NOT_YET, "A language model marks the answers, and it can be wrong too.")
    weak = (
        f"It agrees this often with a second, blind marking (kappa {agreement['kappa']}). It let "
    )
    weak += f"{len(agreement['judge_let_through'])} answers pass that the other marking failed."
    return score(name, agreement["agree"], weak)


def label_score():
    first = [r for r in read_rows(RESULTS / "label_check.csv") if r["sample"] == "first 30"]
    agreed = sum(row["agree"] == "yes" for row in first)
    weak = "A language model wrote the answer key. The author checked this random sample by hand. "
    return score("Answer key", f"{agreed}/{len(first)}", weak + "Rejected rows were made again.")


def score_rows(read=load):
    """`read` gives a result file as a dict, or {} when it is not there."""
    return [
        *agreement_scores(read(CHECKS)),
        *fresh_scores(read(FRESH)),
        *question_scores(read(ANSWERS), read("phase-8-ranges.json")),
        hidden_score(read("phase-12-hidden.json")),
        judge_score(read("phase-8-agreement.json")),
        label_score(),
    ]


def score_run(read=load):
    """What the page says about the run behind the agreement scores."""
    checks = read(CHECKS)
    return {"date": checks["date"][:10], "commit": checks["commit"], "model": checks["model"]}
