"""Words that make code doubt a clause, and words that it may ignore.

app/compare_clause.py and app/law_words.py read them. They were in app/clause_rules.py, which grew
past its size limit; that file keeps the patterns of each protected clause, this one the words
that count for every clause.
"""

# Words that the official texts use too, but that can also take a right back.
DOUBT = (
    r"\bexcept|\bexclu|\bunless\b|notwithstanding|\bnot\b|\bno (?!\W)|\bonly\b|subject to|deduct"
    r"|\blater\b|extension|extended|\bunsold\b|\bdecide"
)
# "Lift with a warranty of the maker for two years" is not the duty of the builder.
MAKER = (
    r"^(?!.*(?:promoter|developer|builder|defect)).*(?:warranty|guarantee).*(?:maker|manufactur)"
    r"|^(?!.*(?:promoter|developer|builder|defect)).*(?:maker|manufactur).*(?:warranty|guarantee)"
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
