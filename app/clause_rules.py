"""The word rules for finding and comparing the protected clauses, written from the law's wording.

app/check.py reads this table. Each part belongs to one row of data/protected.csv ("row" counts
inside the clause). The first part of a clause is its main rule. This file has only patterns.
"""

BUYER = r"(?:allottee|purchaser|buyer)"
# The law puts the duty on the builder: "may", or the buyer acting, is not the same (review A7).
BUILDER_SHALL = [r"promoter|developer|builder", r"\bshall\b"]
# A buyer who never signs has no agreement yet, so that case is another subject. Only the words
# of the official form, so "fails to execute any document" in a default clause is judged (A5).
UNSIGNED = r"fails? to execute (?:and (?:deliver|register)|(?:this|the said) agreement)"
# The parking must stand near the promise. The sale of the flat can name it far behind, as a price.
PARKING_DEAL = (
    r"\b(?:sell|allot|allots|allotted)\b.{0,80}(?:parking|garage)"
    r"|(?:parking|garage).{0,80}\b(?:sold|allotted)\b"
)
# A refund counted from a later event, such as the sale of the flat to someone else (review A3).
REFUND_LATE = r"possession|hand(?:ing|ed)? ?over|\bsale of the|\bsold\b|resale|booking|allotment"

# about: a sentence belongs to the part when all of these are in it, and nothing of "other".
# limit: the amount in the law, and if it is the "most" or the "least" that is allowed.
# start: must follow the amount. wrong_start: the time is counted from something else.
# needs: without it we are not sure. must: without it the clause differs. wrong: breaks the rule.
# skip: an amount in the same sentence that is about something else.
# silent: the label when the subject is there but no amount. optional: it may be left out.
PARTS = {
    "society": [
        {
            "row": 0,
            "about": [r"society|association", r"form|regist|appl"],
            "other": r"transferred|\bconvey",  # not "the transfer of the last flat" (A5)
            "limit": ("most", (3, "months")),
            "start": r"\b51 %.*book|majority.*book",
            "wrong_start": r"(?<!\b51) %|possession|occupancy|completion|last|\bsold\b|unsold|minimum",
            # The official form gives the buyer some days to sign and return papers.
            "skip": r"within \d+ days of the same being forwarded",
            "needs": BUILDER_SHALL,
        },
    ],
    "conveyance": [
        {
            "row": 0,
            # "The land shall be handed to the society" is a conveyance in plain words (review A10).
            "about": [
                r"conveyance|transferred|convey\b|hand(?:ed)? (?:over )?to the (?:society|association)",
                r"title|convey|\bland\b",
            ],
            "limit": ("most", (3, "months")),
            "start": r"occupancy certificate",
            "wrong_start": r"possession|completion|\bsold\b|unsold|last (?:flat|apartment|unit)|full payment",
            "needs": BUILDER_SHALL,
        },
    ],
    "defects": [
        {
            "row": 0,
            "about": [r"defect|warranty|guarantee"],
            "limit": ("least", (5, "years")),
            # "no warranty for leakage" takes the repair back without the word defect (review A10).
            "wrong": r"\bno (?:warranty|guarantee)",
            "start": r"hand(?:ing|ed)? ?over|possession",
            "wrong_start": r"occupancy|completion|booking|date of (?:this )?agreement",
            # The time for the repair itself is another limit than the five years.
            "skip": r"rectif.{0,60}within \d+ days|within \d+ days.{0,40}rectif",
        },
        {
            "row": 0,
            "about": [r"defect", r"rectif|repair"],
            "needs": [
                r"own costs?|without (?:any )?(?:further |extra )?charge|free of (?:cost|charge)"
            ],
            "wrong": rf"cost of the {BUYER}|{BUYER}(?:'s| at his) (?:own )?cost",
        },
    ],
    "carpet area": [
        {
            "row": 0,
            # "the area of the Apartment may be 10% smaller" names no carpet area (review A10).
            "about": [
                r"carpet area|area of the (?:apartment|flat|unit|premises)",
                r"variation|vary|change|differ|tolerance|increase|reduc|smaller|larger|\bless\b",
            ],
            "limit": ("most", (3, "%")),
        },
        {
            "row": 1,
            "about": [r"refund|return|pay back", r"excess|carpet area"],
            "limit": ("most", (45, "days")),
            # The law names no start, so a start here is only a doubt, never "differs".
            "start": "",
            "wrong_start": REFUND_LATE,
            "needs": [r"interest"],
            "wrong": r"without (?:any )?interest",
        },
    ],
    "missed payments": [
        {
            "row": 0,
            "about": [r"default|instal?lment|payment", r"terminat|cancel|forfeit"],
            "other": UNSIGNED,
            "limit": ("least", (3, "defaults")),
            # Ending the agreement on one default is the opposite of the rule (review A2, A10).
            "wrong": r"(?<!without )\bany (?:one |single )?default\b|\bdelays? any (?:1 )?payment",
            "silent": "not sure",
        },
        {
            "row": 1,
            "about": [r"notice", r"terminat|cancel"],
            "other": UNSIGNED,
            "limit": ("least", (15, "days")),
            "needs": [r"regist?ered post|\bRPAD\b", r"e-?mail"],
        },
        {
            "row": 2,
            "about": [r"refund|return|pay back", r"terminat|cancel"],
            "other": UNSIGNED,
            "limit": ("most", (30, "days")),
            "start": r"terminat|cancel",
            "wrong_start": REFUND_LATE,
        },
    ],
    "parking": [
        {
            "row": 0,
            "about": [PARKING_DEAL],
            # The introduction of the official form names the parking once, without details.
            "other": r"if applicable",
            "needs": [r"\bnos?\b|number", r"situated|basement|stilt|podium|level|open"],
        },
        {
            "row": 1,
            "about": [PARKING_DEAL, r"garage|\bcovered|stilt|basement|podium|mechani"],
            "other": r"if applicable",
            "must": [r"length", r"breadth|breath|width", r"vertical clearance|height"],
        },
        {
            "row": 3,
            # "The Allottee shall pay Rs. 5,00,000 for the open parking" names no sale (A4).
            "about": [rf"{PARKING_DEAL}|\bpay\b.{{0,80}}parking", r"open (?:car )?parking"],
            # A price in any form: "Rs", "₹" or "INR" (review A4).
            "wrong": r"(?<!without )(?<!without any )consideration|\bprice\b|\bRs\b|₹|\bINR\b",
            "optional": True,
        },
    ],
}

# Words that the official texts use too, but that can also take a right back.
DOUBT = (
    r"\bexcept|\bexclu|\bunless\b|notwithstanding|\bnot\b|\bno (?!\W)|\bonly\b|subject to|deduct"
    r"|\blater\b|extension|extended|\bunsold\b|\bdecide"
)
# Other words for the same thing. They never change a rule.
SAME_WORDS = (
    "an and or of in on at to by from for with within as is are be shall will has have which that "
    "the this these such said any developer builder purchaser buyer flat unit possession handing "
    "over handed after later no exceed height case than free cost charge email mail"
)
# The same words in the official texts (Order 60/2024 and the Rules of 2019) are no reason to doubt.
OFFICIAL = (
    r"in case it is not possible to rectify such defects|subject to a variation cap"
    r"|subject to adjustment and recovery of any agreed liquidated damages"
    r"|subject to his right to dispose of the remaining apartments, if any"
    r"|excluding basements and podiums"
)
# Next to a highest limit these words are harmless. Next to the five years they would be a cap.
AT_MOST = r"|(?:not|no) later than|not exceed|in no case exceed"
