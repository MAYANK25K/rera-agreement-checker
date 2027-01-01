"""Times the check of one agreement of 200 pages against the limit of MAX_SECONDS.

Run by hand, with nothing else running: uv run python -m evals.time_long_file. Each page is a full
page of a made agreement. It uses no model. It writes phase-11-long-file.json.
"""

import json
import time

from app.check_file import check_file
from app.settings import NUMBERS
from evals.check_agreements import about_run
from evals.make_drawn import FINE, text_of
from evals.run import EVALS
from evals.small_pdf import build, text_pages


def main():
    limit, most = NUMBERS["MAX_SECONDS"][0], NUMBERS["MAX_PAGES"][0]
    pages = text_pages(text_of(FINE))
    data = build((pages * (most // len(pages) + 1))[:most])
    start = time.perf_counter()
    # Ten times the limit, so that a slow run still gives a number.
    found = check_file(data, most, 10 * limit)
    seconds = round(time.perf_counter() - start, 1)
    facts = {"pages": found["pages"], "error": found.get("error"), "seconds": seconds}
    result = about_run(None) | facts | {"limit": limit, "in_time": seconds < limit}
    file = EVALS / "results" / "phase-11-long-file.json"
    file.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    print(facts, "limit", limit)


if __name__ == "__main__":
    main()
