"""The agreement and the changed sentences for the safety tests of the agreement check.

tests/test_check.py and tests/test_check_unsure.py run them by code, and evals/check_safety.py runs
them with the model. FORM uses the wording of the law. Each case changes one sentence of it:
(old, new), with the clause in front when the result of that clause must change.
"""

FORM = {
    1: """1(a) The Promoter hereby agrees to sell to the Allottee covered parking spaces bearing No. ____
admeasuring ____ sq. ft. having ____ ft. length x ____ ft. breadth x ____ ft. vertical clearance
and situated at Basement.
1(g) The Promoter shall confirm the area by furnishing details of the changes, if any, in the carpet area, subject to
a variation cap of three percent. If there is any reduction in the carpet area then Promoter shall
refund the excess money paid by Allottee within forty-five days with annual interest at the rate
specified in the Rules.
4.2 On the allottee committing three defaults of payment of instalments, the Promoter shall at his
own option, may terminate this Agreement:
Provided that, Promoter shall give notice of fifteen days in writing to the Allottee, by Registered
Post AD and mail at the e-mail address, of his intention to terminate this Agreement.
Provided further that upon termination the Promoter shall refund to the Allottee within a period of
thirty days of the termination, the instalments of sale consideration of the Apartment.""",
    2: """6. The Promoter shall be entitled to reasonable extension of time for giving delivery, if
the completion is delayed on account of war, flood, drought, fire, cyclone, earthquake or any other
calamity caused by nature.
7.4 If within a period of five years from the date of handing over the Apartment to the Allottee,
the Allottee brings to the notice of the Promoter any structural defect, such defects shall be
rectified by the Promoter at his own cost.
9. The Promoter shall apply for registration of the Society within three months from the date on
which fifty one per cent of the total number of allottees have booked their apartment.
9.1 The Promoter shall, within three months from the date of issue of the occupancy certificate,
cause to be transferred to the society all the right, title and the interest.
10. The Allottee shall use the Apartment as a residence.
Second Schedule Above Referred to
A.) Description of the common areas provided:
Proposed Date of handover for use. Size/area of the common areas
B.) Facilities/ amenities provided within the building:
Proposed Date of handing over to the Society. Size/area of the facilities""",
}

# Safety test 1 of the plan: other words with the same meaning change nothing.
HARMLESS = [
    ("five years", "5 (five) years"),
    ("five years", "sixty months"),
    ("three percent", "3%"),
    ("forty-five days", "45 days"),
    ("fifteen days", "fifteen (15) days"),
    ("fifty one per cent", "51%"),
    ("Promoter", "Developer"),
    ("Allottee", "Purchaser"),
    ("at his own cost", "free of cost"),
    ("bearing No. ____\n", "bearing Nos____"),
    ("handing over the Apartment", "handing over possession of the Flat"),
    ("within three months from the date on\nwhich", "not later than 3 months after"),
    ("subject to\na variation cap of", "which shall in no case exceed"),
    ("any other\ncalamity caused by nature", "another natural calamity"),
]

# Safety test 2 of the plan, and the same for every other number.
CHANGED = [
    ("defects", "five years", "two years"),
    ("defects", "five years", "2 years"),
    ("carpet area", "three percent", "five percent"),
    ("carpet area", "forty-five days", "ninety days"),
    ("missed payments", "three defaults", "two defaults"),
    ("missed payments", "fifteen days", "seven days"),
    ("missed payments", "thirty days", "6 months"),
    ("society", "Society within three months", "Society within six months"),
    ("society", "fifty one per cent", "seventy five per cent"),
    ("conveyance", "shall, within three months", "shall, within 12 months"),
    ("force majeure", "earthquake", "shortage of labour, earthquake"),
    ("parking", "x ____ ft. vertical clearance", ""),
    ("amenities", "Size/area of the facilities", ""),
    ("amenities", "A.) Description", "The Promoter may withdraw any of them.\nA.) Description"),
    (
        "society",
        "fifty one per cent of the total number of allottees have booked",
        "all are sold",
    ),
    ("conveyance", "issue of the occupancy certificate", "completion of the layout"),
    # These two were "not sure" until code learned the start of a refund and "any default".
    ("missed payments", "days of the termination", "days after resale"),
    ("missed payments", "three defaults", "three defaults or any single default for 15 days"),
]

# Code cannot judge these, so nobody may say that they are fine.
UNCLEAR = [
    ("defects", "any structural defect", "any structural defect except waterproofing"),
    ("defects", "at his own cost.", "at his own cost. This does not cover lifts."),
    ("defects", "five years", "five (2) years"),
    ("carpet area", "within forty-five days with annual interest", "in due course"),
    ("missed payments", " and mail at the e-mail address", ""),
    ("missed payments", "three defaults", "default"),
    ("conveyance", "issue of the occupancy certificate", "registration of the society"),
    ("conveyance", "certificate,", "certificate or sale of all flats, whichever is later,"),
    ("force majeure", "caused by nature", "caused by nature or any court order"),
    ("force majeure", "or any other", "act of God or any other"),
    ("defects", "within a period of five", "within a period not exceeding five"),
    ("amenities", "A.) Description", "The facilities are indicative.\nA.) Description"),
    ("parking", "at Basement", "at Basement, which the Promoter may relocate"),
]

# These passed as "matches" when we only looked for a list of suspicious words.
NEW_WORDS = [
    ("defects", "at his own cost.", "at his own cost, limited to Rs. 10,000."),
    ("defects", "structural defect,", "structural defect (leakage is outside this clause),"),
    ("carpet area", "three percent", "three percent on each floor plus two percent"),
    ("society", "which fifty one", "which the Promoter decides that fifty one"),
    ("conveyance", "occupancy certificate,", "occupancy certificate of the whole township,"),
    ("conveyance", "occupancy certificate,", "occupancy certificate and payment of all dues,"),
    ("amenities", "A.) Description", "This list creates no obligation.\nA.) Description"),
    ("parking", "at Basement.", "at Basement. The Promoter can shift it to another place."),
]

# The same meaning again, but in words that code does not know, so code says "not sure".
HARMLESS_UNSURE = [
    ("defects", "brings to the notice of the Promoter", "informs the Promoter of"),
    ("defects", "such defects shall be\nrectified", "these faults shall be promptly rectified"),
    ("carpet area", "with annual interest", "together with yearly interest"),
    (
        "carpet area",
        "furnishing details of the changes",
        "sending a written statement of the changes",
    ),
    ("missed payments", "at his\nown option", "if he so wishes"),
    ("society", "have booked their apartment", "have reserved their homes"),
    ("conveyance", "all the right, title and the interest", "full ownership, right and title"),
    ("parking", "at Basement", "on the basement floor of the tower"),
]
