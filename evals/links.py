"""Finds the links that a legal text names itself: "Order 57/2024", "section 14(3)", "rule 9".

evals/compare_links.py calls it. Regular expressions only, no model. A link goes from a piece to a
document, or to a section of the Act or a rule of the 2017 Rules, and keeps the words that name it.
Sections of other laws are left out, because we do not have those texts.
"""

import re

ACT, RULES = "act-2016", "rules-2017"
# The forms after this page of the 2017 Rules have their own numbers 1, 2, 3, which are no rules.
LAST_RULE_PAGE = 111
PAPER = re.compile(r"(?<![\d/])0?(\d{1,3})[A-Z]?\s*/\s*(20\d\d)\b")
KIND = re.compile(r"\b(?:order|oder|circular)s?\b", re.IGNORECASE)
SECTION = re.compile(
    r"(?:\bsub-?\s?(?:section|rule)s?\s*\(?(?P<before>\d+[A-Z]?)\)?\s+of\s+)?"
    r"(?<![-\w])(?P<kind>section|rule)s?\s*(?P<number>\d+[A-Z]?)\b\s*(?:\((?P<after>\d+[A-Z]?)\))?",
    re.IGNORECASE,
)
# The name of the law after "section 5 of the ...". Names that start like OURS mean our Act.
LAW = re.compile(
    r"(?:\s*\(\w+\))*\s*(?:of|under)\s+(?:the\s+)?((?:[A-Z][^.;]{0,90}?)?\b(?:Act|Code|Ordinance)\b|that Act)"
)
# "5. Withdrawal of": at the start of a line, or after a full stop, where the PDF lost the line break.
START = re.compile(r"(?:^\s*|\.\s+)(\d+)\.\s+(?=[A-Z(])", re.MULTILINE)
OURS = ("Act", "Real Estate", "Maharashtra Real", "RERA", "MahaRERA")


def paper_links(text, papers):
    """papers: {(number, year): document}. The word order or circular must stand shortly before."""
    out = []
    for m in PAPER.finditer(text):
        before = text[max(0, m.start() - 60) : m.start()]
        kind = list(KIND.finditer(before))
        doc = papers.get((int(m[1]), int(m[2])))
        if kind and doc:
            out.append((doc, "", before[kind[-1].start() :] + m[0]))
    return out


def section_links(text):
    out = []
    for m in SECTION.finditer(text):
        law = LAW.match(text[m.end() :])
        if law and not law[1].startswith(OURS):
            continue
        doc = ACT if m["kind"].lower() == "section" else RULES
        part = m["before"] or m["after"]
        out.append((doc, m["number"] + (f"({part})" if part else ""), m[0]))
    return out


def sections_of(pieces):
    """{(document, section number): its pieces}, for the Act and the 2017 Rules. A piece belongs to
    the last number that started a line before its end. Numbers only go up, so "2." in a list is no rule."""
    out = {}
    for doc in (ACT, RULES):
        now = 0
        for p in (p for p in pieces if p["doc"] == doc):
            if doc == RULES and p["page"] > LAST_RULE_PAGE:
                break
            # A piece that opens with a new number has nothing of the section before it.
            inside = set() if re.match(rf"\s*({now + 1}|{now + 2})\.\s", p["text"]) else {now}
            for m in START.finditer(p["text"]):
                if now < int(m[1]) <= now + 2:
                    now = int(m[1])
                    inside.add(now)
            for number in inside - {0}:
                out.setdefault((doc, str(number)), []).append(p)
    return out


def paper_names(docs):
    """{(38, 2022): "order-38-2022"} for every order and circular that we have."""
    parts = [doc.split("-") for doc in docs]
    return {(int(p[1]), int(p[2])): "-".join(p) for p in parts if p[0] in ("order", "circular")}


def links_of(piece, papers):
    """The links of one piece, each target once. A link to its own document or section is dropped."""
    text = " ".join(piece["text"].split())
    found = {}
    for doc, section, words in paper_links(text, papers) + section_links(text):
        own = doc == piece["doc"] and (not section or section == piece["clause"])
        if not own:
            found.setdefault((doc, section), words)
    return [
        {"from": piece["id"], "to_doc": doc, "to_section": section, "words": words}
        for (doc, section), words in found.items()
    ]


def make_links(pieces):
    """All links that lead to a piece. "section 195" can only be another law, the Act ends at 92."""
    papers, sections = paper_names({p["doc"] for p in pieces}), sections_of(pieces)
    links = [link for p in pieces for link in links_of(p, papers)]
    return [link for link in links if targets(link, pieces, sections)]


def named_part(whole, name):
    """The pieces of one part. A long part runs on in pieces without a clause name of their own."""
    inside, part = False, []
    for p in whole:
        inside = p["clause"] == name or (inside and not p["clause"])
        if inside:
            part.append(p["id"])
    return part


def targets(link, pieces, sections):
    """The pieces that a link points to. The exact part, such as 14(3), when a piece has that name."""
    if not link["to_section"]:
        return [p["id"] for p in pieces if p["doc"] == link["to_doc"]]
    number = link["to_section"].split("(")[0]
    whole = sections.get((link["to_doc"], number), [])
    return named_part(whole, link["to_section"]) or [p["id"] for p in whole]
