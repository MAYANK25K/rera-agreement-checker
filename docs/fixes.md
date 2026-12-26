# Fixes

Each entry says what was wrong, why, and what we did. Numbers come from a run of the code.

## 1. A right quote was reported as wrong
What I saw:    real sentences were "not in the document" when a word was split at the end of a line
Why:           the PDF library writes the mark U+FFFE and not a hyphen there (21 places in our documents)
What I changed: that mark becomes a hyphen when a page is read (`data/get_docs.py`)
Before, after: every quote in `data/protected.csv` and `evals/agreements/made.csv` is found now. There is a test for it
Decision:      kept

## 2. A list of replaced rules was not complete
What I saw:    `data/sources.csv` said that the 2019 amendment changes rules 6 and 9 only
Why:           I looked for the rules about our eight clauses and did not list the rest
What I changed: read all three pages again and added rules 3, 5 and 7. The lowest registration fee was one of them
Before, after: not a score. A question about the fee would have got the old amount as its right answer
Decision:      kept

## 3. A comma moved the columns of a CSV file
What I saw:    a document "has changed at its source", but it had not
Why:           I wrote a note with commas and without quotes, so the note was read as the hash
What I changed: quotes around the note, a test for the document list, and the label check now reports moved columns (`evals/check_labels.py`)
Before, after: the new test failed on the old check and passes now
Decision:      kept
