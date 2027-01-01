// The fixed words of the page and of the report, in easy English.
//
// The page, report.js and the demo page use them. The keys are the names that the web API sends.
// MOST_BYTES is the same limit as MAX_MB in app/settings.py, and MOST_LETTERS as in app/question.py.
export const MOST_BYTES = 20 * 1024 * 1024;
export const MOST_LETTERS = 500;

export const WARNING = "This is not legal advice. A lawyer must confirm.";

// A language model reads the clauses that code is not sure about, and that is slow.
export const CHECKING = "Checking your agreement. This can take up to a minute.";

// The same reasons as in app/feedback.py. No free text, because it could hold a name.
export const VOTES = {
  check: {
    title: "Was this result right?",
    thanks: "Thank you. We store only your choice, not your file.",
    reasons: [
      "The result is wrong.",
      "The quote or the page is wrong.",
      "I do not understand the reason.",
      "Something else.",
    ],
  },
  answer: {
    title: "Was this answer right?",
    thanks: "Thank you. We store only your choice, not your question.",
    reasons: [
      "The answer is wrong.",
      "A quote or a page of the answer is wrong.",
      "I do not understand the answer.",
      "Something else about the answer.",
    ],
  },
};

// Half of the saved answers took 23 seconds, one in ten more than 100 (phase-7-answers-search.json).
export const ASKING =
  "Looking for the rules and writing the answer. This often takes half a minute, sometimes a few minutes.";

export const NOT_FOUND = "We did not find this in your agreement.";

// Code reads one clause at a time, so it cannot know what every other sentence does to it.
export const READ_ALL =
  "Another sentence in your agreement can still change it, so read the whole agreement or ask a lawyer.";
export const BESIDE = `"Matches" means: this clause says what the rules ask for. ${READ_ALL}`;

export const LABELS = {
  matches: { word: "Matches", means: `This clause says what the rules ask for. ${READ_ALL}` },
  differs: { word: "Differs", means: "We found the clause, but it does not follow the rule." },
  missing: { word: "Missing", means: "We did not find this clause in your agreement." },
  "not sure": {
    word: "Not sure",
    means: "The program could not decide, so please read this clause yourself and ask a lawyer.",
  },
};

// How an answer to a question ended. "not sure" has its word in LABELS.
export const ANSWERS = { answered: "Answered", "not found": "Not found" };

export const CLAUSES = {
  "force majeure": "Delay for reasons nobody controls (force majeure)",
  society: "Forming the housing society",
  conveyance: "Giving the building and land to the society (conveyance)",
  defects: "Free repair of building defects",
  "carpet area": "Change in the carpet area",
  "missed payments": "If you miss payments",
  parking: "Parking details",
  amenities: "Common areas and amenities",
};

// A new clause or label from the API still shows its own name and does not break the page.
export const clauseName = (clause) => CLAUSES[clause] ?? clause;
export const labelWord = (label) => LABELS[label]?.word ?? ANSWERS[label] ?? label;

// A person sees these words, but they are a picture or drawn lines. Nothing to say gives "".
export function unreadText(pages = []) {
  if (!pages.length) return "";
  const where = pages.length > 1 ? `Pages ${pages.join(", ")} have` : `Page ${pages[0]} has`;
  return `${where} words that we could not read, such as a picture. Please read them yourself.`;
}

export function countLabels(rows) {
  return Object.entries(LABELS)
    .map(([label, { word }]) => `${word}: ${rows.filter((row) => row.label === label).length}`)
    .join(", ");
}
