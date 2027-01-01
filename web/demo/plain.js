// Turns one result into short, easy sentences for the buyer, and into the message for the builder.
//
// list.js, desk.js and mail.js use it. `mark` comes from app/marks.py: the words of the agreement
// that decide the result. Bold parts stand between two "|", so no text is ever used as HTML.
const TITLES = {
  "force majeure": "Reasons for delay",
  society: "Housing society",
  conveyance: "Handing over the building",
  defects: "Free repairs",
  "carpet area": "Carpet area",
  "missed payments": "Missed payments",
  parking: "Parking space",
  amenities: "Amenities",
};
// What an amount means for the buyer. The keys are the rules of data/protected.csv.
export const AMOUNTS = {
  "Free repair of defects reported within 5 years from possession": "Repairs are free for {}.",
  "The area may change by at most 3%": "Your flat can change in size by {}.",
  "Extra money goes back within 45 days with yearly interest": "Money for a smaller flat comes back in {}.",
  "The builder may end the agreement only after 3 missed instalments": "The builder can cancel after {}.",
  "And only after 15 days of written notice by registered post and email": "The builder warns you {} before cancelling.",
  "The buyer's instalments go back within 30 days": "After a cancellation your money comes back in {}.",
  "The builder applies within 3 months after 51% of the buyers have booked": "The builder applies for your society within {}.",
  "Within 3 months from the occupancy certificate": "The building goes to your society within {}.",
};
const LONG = { months: 1, years: 12 };

export const title = (row) => TITLES[row.clause] ?? row.clause;
const bold = (text) => `|${text.replaceAll("|", "")}|`;
const easy = (amount) =>
  amount.replace(" %", "%").replace(/^1 default$/, "1 missed instalment").replace(/defaults$/, "missed instalments");
const unit = (amount) => amount.replace(/^\S+ /, "").replace(/([^%s])$/, "$1s");

// "It says 2 years, the rule 5 years." gives both amounts. When the units have nothing to do with
// each other, the sentence may be about something else, and then we only repeat what it says.
function amounts(reason) {
  const [, says, rule] = reason.match(/^It says (.+?), the rule (.+)\.$/) ?? [];
  if (!says) return null;
  const same = unit(says) === unit(rule) || (LONG[unit(says)] && LONG[unit(rule)]);
  const short = unit(says) === unit(rule) && !rule.includes("%") ? rule.split(" ")[0] : easy(rule);
  return { says: bold(easy(says)), rule: short, same };
}

const list = (words) => words.join(", ").replace(/, ([^,]*)$/, " or $1");

// The line under the title, so the list can be read without opening anything.
export function short(row, mark = {}) {
  const found = amounts(row.reason);
  if (row.label === "matches") return "";
  if (row.label === "missing") return "Not found in your agreement";
  if (row.label === "not sure") return "We could not decide";
  if (found) return `${found.says}, the rule is ${found.rule}`;
  if (row.reason.includes("is not a reason")) return `Adds ${bold(mark.words || "another reason")}`;
  if (mark.lacks?.length) return `No ${list(mark.lacks)}`;
  if (row.reason.includes("counted from")) return "The time starts at another point";
  if (mark.words) return `Says ${bold(mark.words)}`;
  return "Goes against the rule";
}

// What the agreement says, in one sentence.
export function says(row, mark = {}) {
  const found = amounts(row.reason);
  if (row.label === "missing") return "We did not find this rule.";
  if (row.label === "not sure") return `We could not decide. ${row.reason}`;
  if (row.label === "matches") return row.reason;
  if (found) return (found.same && AMOUNTS[row.rule] ? AMOUNTS[row.rule] : "This sentence says {}.").replace("{}", found.says);
  if (row.reason.includes("is not a reason") && mark.words) return `The builder may be late because of ${bold(mark.words)}.`;
  if (mark.lacks?.length) return `It gives no ${list(mark.lacks)}.`;
  if (row.reason.includes("counted from") && mark.words) return `The time is counted from ${bold(mark.words)}.`;
  if (row.reason.includes("opposite") && mark.words) return `It says ${bold(mark.words)}. That goes against the rule.`;
  return row.reason;
}

const NUMBERS = ["no", "one", "two", "three", "four", "five", "six", "seven", "eight"];

export function heading(rows) {
  const count = (...labels) => rows.filter((row) => labels.includes(row.label)).length;
  const ask = count("differs", "missing");
  const read = count("not sure");
  if (ask) return `Ask about ${NUMBERS[ask]} ${ask === 1 ? "thing" : "things"} before you sign`;
  if (read) return `Read ${NUMBERS[read]} ${read === 1 ? "clause" : "clauses"} yourself before you sign`;
  return `These ${NUMBERS[rows.length]} clauses match the rules`;
}

// The message asks and does not accuse, because the check can be wrong.
export function letter(rows, marks = {}) {
  const points = rows.map((row, n) => {
    const where = row.label === "missing" ? "" : `, page ${row.page}`;
    const text = short(row, marks[row.clause]).replaceAll("|", "").replace("in your agreement", "in the agreement");
    return `${n + 1}. ${title(row)}${where}: ${text}.\n   Rule: ${row.rule}.\n   Source: ${row.doc_title}, page ${row.rule_page}.`;
  });
  return [
    "Hello,",
    "I have read the draft agreement for sale. Before I sign, please look at the points below. Please correct them, or tell me why they are different from the rule.",
    ...points,
    "Please send me the corrected draft.",
    "Thank you",
  ].join("\n\n");
}
