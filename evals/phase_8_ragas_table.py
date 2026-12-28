"""Writes the Ragas part of the phase 8 README: Ragas beside our marks, and why the two differ.

evals/phase_8_tables.py calls it. Every number comes from phase-8-ragas-compare.json, made by
evals/ragas_compare.py from the Ragas scores and from the inside steps that evals/ragas_why.py saved.
"""

WHY_HEAD = "| Answer | Faithfulness | Statements not in the clauses | Of them a source line, a text"
WHY_HEAD += " number or the lawyer line | Factual correctness | Answer claims the facts hold |"
WHY_HEAD += " Fact claims missing from the answer |"
# The parts of phase-8-ragas-compare.json that the reasons need, by the start of their names.
RECALL, LABELLER = "context_recall", "factual_correctness against right answer (labeller)"


def ragas_lines(c):
    if not c:
        return ["Not run yet: Ragas has not scored the answers."]
    lines = ["| Ragas score against our mark | Answers | Agree | Kappa | Mean Ragas, ours pass |"]
    lines[0] += " Mean Ragas, ours fail | Ragas failed |"
    lines.append("|---|---|---|---|---|---|---|")
    for name, s in c.items():
        if isinstance(s, dict) and name not in ("sample", "why"):
            cells = [s["rows"], s["agree"], s["kappa"], s["mean_ragas_where_ours_pass"]]
            cells += [s["mean_ragas_where_ours_fail"], s["ragas_failed"]]
            lines.append(f"| {name} | " + " | ".join(map(str, cells)) + " |")
    recall, labeller = part(c, RECALL), part(c, LABELLER)
    return lines + ["", sample_note(c), "", *why_lines(c.get("why"), recall, labeller)]


def part(c, start):
    return next((s for name, s in c.items() if name.startswith(start)), {})


def sample_note(c):
    note = f"Ragas {c['ragas']}, judge model {c['judge_model']}, a 1.0 counts as a pass."
    s = c.get("sample")
    if s:
        note += (
            f" A fixed sample of the marked answers, {s['per_group']} from each group, "
            f"seed {s['seed']}: all of them would take too long on one server slot."
        )
    if s and s.get("reached", 0) < s.get("drawn", 0):
        note += (
            f" The run was cut off after {s['reached']} of the {s['drawn']} drawn answers, so these"
            f" groups have no Ragas score: {', '.join(s['groups_without_scores'])}. A score that"
            ' broke is counted under "Ragas failed" and left out of the rest.'
        )
    return note


def why_table(why):
    lines = [WHY_HEAD, "|---|---|---|---|---|---|---|"]
    for i, w in why.items():
        cells = [w["faithfulness"], f"{w['not_in_clauses']} of {w['statements']}"]
        cells += [w["not_in_clauses_about_form"], w["factual_correctness"]]
        cells += [f"{w['answer_claims_in_facts']} of {w['answer_claims']}"]
        cells += [w["fact_claims_not_in_answer"]]
        lines.append(f"| {i} | " + " | ".join(map(str, cells)) + " |")
    return lines


def faithfulness_point(why):
    missed = sum(w["not_in_clauses"] or 0 for w in why.values())
    form = sum(w["not_in_clauses_about_form"] or 0 for w in why.values())
    return (
        "- Faithfulness reads every line of the answer as a claim, also the source lines and the"
        f" lawyer line at the end, which no clause holds: {form} of the {missed} statements it did"
        " not find in the clauses are such lines. So it can hardly give 1.0 to an answer in our"
        " form, even when code has found every quote in its clause."
    )


def correctness_points(why, labeller):
    empty = [i for i, w in why.items() if w["answer_claims_in_facts"] == 0]
    empty = [i for i in empty if why[i]["fact_claims_not_in_answer"] == 0]
    let_through = [i for i in labeller.get("ragas_pass_ours_not", []) if i in why]
    return [
        (
            "- Factual correctness in the mode recall is tp / (tp + fn), and tp counts the claims of"
            ' the answer that the facts alone hold. Our facts are short (such as "Five years"), and'
            f" a whole sentence of the answer says more than they do, so in {len(empty)} of the"
            f" {len(why)} answers tp is 0 and the score is 0.0, although no fact is missing from the"
            " answer (fn 0)."
        ),
        (
            "- A claim of the answer that the facts do not hold is never counted in this mode."
            f" {', '.join(let_through) or 'No answer'} passed Ragas and failed the labeller, who"
            " found a wrong rule in the answer's own words; the needed facts stood in its quote."
        ),
    ]


def recall_point(recall):
    lenient = recall.get("ragas_pass_ours_not", [])
    unsent = [i for i in lenient if not all(recall["part_of_label_quote_sent"][i])]
    seen = " (for q-025 the same rule of three defaults is in the model form of Order 60/2024)"
    return (
        f"- Context recall passed {len(lenient)} answers whose whole label quote did not reach the"
        f" model ({', '.join(lenient)}). In {len(unsent)} of them no piece of at least one label"
        f" quote was sent at all, and Ragas found the facts in other pieces"
        f"{seen if 'q-025' in unsent else ''}. Ours asks for the label's own quote, Ragas for the"
        " facts anywhere."
    )


def why_lines(why, recall, labeller):
    if not why:
        return ["Not run yet: the inside steps of Ragas were not made."]
    n, same = len(why), sum(w["same_as_saved"] for w in why.values())
    return [
        (
            f"**Why Ragas differs.** `evals/ragas_why.py` made the inside steps of Ragas again for"
            f" {n} answers, chosen by hand among the differences (its statements and its verdict on"
            f" each); they give the saved scores for {same} of the {n}."
        ),
        "",
        *why_table(why),
        "",
        faithfulness_point(why),
        *correctness_points(why, labeller),
        recall_point(recall),
        "",
        (
            "So Ragas does not replace the judge and the labeller here: its scores follow the form"
            " of our answers and the length of our facts as much as the answers. No decision uses"
            " them."
        ),
    ]
