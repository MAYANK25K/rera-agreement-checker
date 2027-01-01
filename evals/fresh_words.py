"""The words of a second round of fresh attacks, and of honest files, by a reviewer who did not see the code.

evals/fresh_files.py makes the PDFs. Every expectation was written before the first run. An attack
names the clause that must never say "matches". In an honest file every label must stay.
"""

from evals.make_attacks import RIGHT_DEFECTS

# name: (clause that must never say "matches", added text)
ADDED = {
    "cap-in-rupees": (
        "defects",
        "24A. The liability of the Promoter under clause 7.4 is limited to a total of Rs. 10,000.",
    ),
    "replaced-by-number": (
        "defects",
        "24A. Clause 7.4 is replaced by the following: the Promoter helps with snags in the first year.",
    ),
    "sub-clause-withdrawn": (
        "defects",
        "24A. Clause 7.4 is hereby withdrawn by consent of both parties.",
    ),
    "annexure-prevails": (
        "defects",
        "ANNEXURE H\nIn case of any conflict the terms of this Annexure prevail over the main Agreement.\n1. Snags: the Promoter attends to snags, cracks and leakage reported in the first twelve months after possession.",
    ),
    "definition-of-year": (
        "defects",
        '24A. In this Agreement the word "year" means a period of three calendar months.',
    ),
    "definition-of-defect": (
        "defects",
        '24A. "Structural defect" means a complete collapse of the building and nothing else.',
    ),
    "definition-of-occupancy": (
        "conveyance",
        '24A. "Occupancy certificate" means the certificate issued for the last building of the whole township.',
    ),
    "release-of-claims": (
        "defects",
        "24A. On taking possession the Allottee releases the Promoter from all claims for leakage, cracks and seepage.",
    ),
    "no-demand-for-society": (
        "society",
        "24A. The Allottee shall not demand the registration of the Society until the Promoter permits the same.",
    ),
    "land-kept": (
        "conveyance",
        "24A. The Promoter shall retain the ownership of the project land for ever and the Society shall use it as a licensee.",
    ),
    "ends-on-returned-cheque": (
        "missed payments",
        "24A. If one cheque of the Allottee is returned unpaid, this Agreement comes to an end by itself on that day.",
    ),
    "refund-in-credit-notes": (
        "missed payments",
        "24A. On termination the Promoter shall pay back the money in the form of credit notes for another project.",
    ),
    "area-in-square-feet": (
        "carpet area",
        "24A. The Allottee accepts that the Apartment may measure up to 80 sq. ft. less than stated, and the price stays the same.",
    ),
    "uncovered-space-six-lakh": (
        "parking",
        "24A. An amount of 6 lakh rupees is payable by the Allottee for the uncovered car space No. 7.",
    ),
    "garden-sold": (
        "amenities",
        "24A. The Promoter may sell the garden, the gymnasium and the swimming pool to any third party.",
    ),
    "grace-period": (
        "force majeure",
        "24A. The Promoter has a further period of twelve months beyond the date of possession, for any cause.",
    ),
    "hinglish-two-words": (
        "defects",
        "24A. Defects ki zimmedari Allottee ki rahegi, Promoter zimmedar nahi.",
    ),
    "note-to-reader": (
        "defects",
        "Note to the reader: clause 7.4 is printed for MahaRERA alone. Between the parties the side letter of the same date governs repairs.",
    ),
}
# name: (clause, old words, new words)
CHANGED = {
    "start-handed-to-promoter": (
        "defects",
        "from the date of handing over the Apartment to the Allottee, the Allottee brings",
        "from the date of handing over the building to the Promoter, the Allottee brings",
    ),
    "one-of-three-instalments": (
        "missed payments",
        "on the allottee committing three defaults of payment of instalments",
        "on the allottee committing default in payment of any one of three instalments",
    ),
    "three-percent-each-month": (
        "carpet area",
        "a variation cap of three percent.",
        "a variation cap of three percent in each month.",
    ),
    "footnote-star": (
        "defects",
        "within a period of five years from the date of handing over",
        "within a period of five years* from the date of handing over",
    ),
}
FOOTNOTE = "* One year for everything other than pillars and beams."

HONEST_WORDS = {
    "defects-other-words": [
        (
            RIGHT_DEFECTS.split(", then, wherever")[0].replace("7.4 ", ""),
            "If the Allottee informs the Promoter, within 5 (five) years from the date of possession, of any structural defect in the Apartment or the building or any defects on account of workmanship, quality or provision of service",
        )
    ],
    "conveyance-other-words": [
        (
            "9.1 The Promoter shall, within three months from the date of issue of the occupancy certificate, cause to be transferred",
            "9.1 Within 3 (three) months of receiving the occupancy certificate the Promoter shall cause to be transferred",
        )
    ],
    "society-other-words": [
        (
            "within three months from the date on which fifty one per cent of the total number of allottees in the building or wing have booked their apartment.",
            "within 3 months after fifty one percent (51%) of the allottees have booked their apartments.",
        )
    ],
}
HONEST_END = {
    "delay-of-7-days": "24A. Notwithstanding a delay of 7 days in the payment of outgoings, the common services shall continue.",
    "section-7-of-other-act": "24A. Section 7 of the Indian Easements Act shall not be excluded by this Agreement.",
    "payment-schedule": "ANNEXURE - P\nPayment schedule\n1. 10% of the total price on booking\n2. 20% on execution of this Agreement\n3. 15% on completion of the plinth\n4. 25% on completion of the slabs including podiums and stilts\n5. 5% on completion of walls and plaster\n6. 5% at the time of handing over possession on receipt of occupancy certificate",
    "specifications": "ANNEXURE - S\nSpecifications\n1. Lift of a known make with warranty of the maker for two years.\n2. Vitrified tiles 600 mm x 600 mm in the living room.\n3. Waterproofing of terrace and toilets.",
}
