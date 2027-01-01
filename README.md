# RERA Agreement Checker

**Before you sign for a flat in Maharashtra, see what the builder changed in the agreement.**

Builders must use the model agreement of MahaRERA, the state's real estate authority, and some of its clauses may not
be changed. A buyer gets a long PDF and cannot see what is different. This tool reads the PDF, compares eight clauses
that protect the buyer with the official rules, and marks the words that differ on the buyer's own pages.

**Try it: https://mayank25k.github.io/rera-agreement-checker/** No sign-up. The file stays in your browser.

It is not legal advice. A lawyer must confirm every result.

![The result: a list of clauses on the left, the agreement with the marked words on the right](docs/pictures/3-result.png)

## How it looks in use

**1. Choose your agreement.** Or try one of three examples that we made.

![The first page, with the button to choose a PDF](docs/pictures/1-start.png)

**2. Wait a few seconds.** Your browser reads the PDF page by page. Nothing is sent to a server.

![Small pages fill up while the PDF is read](docs/pictures/2-reading.png)

**3. See what differs, and where.** Press a clause: your agreement opens at that page, with the words marked, next to
the rule and a link to the official document. This is the picture at the top.

**4. See what is not there.** A clause that we did not find is named too.

![A clause about free repairs that was not found in the agreement](docs/pictures/4-missing.png)

**5. Ask the builder.** The tool writes a message with each point, its page and its rule. You can change it and copy it.
It sends nothing. You can also download a report.

![The message to the builder, ready to copy](docs/pictures/5-message.png)

It also works on a phone. The whole walk, step by step: [docs/guide.md](docs/guide.md).

## What it checks

| Clause | The question behind it |
|---|---|
| Carpet area | How much smaller may the flat become? |
| Free repairs | How long must the builder repair defects for free? |
| Missed payments | When may the builder cancel the agreement? |
| Reasons for delay | For which reasons may the builder be late? |
| Housing society | When does the builder form the society? |
| Handing over the building | When do the building and land go to the society? |
| Parking space | Are number, type, size and place written down? |
| Amenities | Are the common areas listed, with size and date? |

Each one gets one of four results: **matches**, **differs**, **missing** or **not sure**.

## Two ways to use it

| | Online page | App on your own computer |
|---|---|---|
| Checks an agreement | Yes, by code alone | Yes, and a local language model reads the unclear clauses |
| Answers questions about the rules, with quotes | No, it only shows saved answers | Yes, in English or Hinglish |
| Where the PDF goes | Nowhere, it stays in the browser | Only into the memory of your computer |
| What you need | A browser | Docker, and a graphics card for questions |

## How good is it?

On blank agreements of real builders, the online page is right for 29 of 47 clauses, and the app with its model for 35
of 47. So treat a result as a hint where to look, not as an answer.

110 questions for daily work, and 55 hidden ones that are kept apart, test the answers. "Start" is the two simple ways
we began with: whole documents in the prompt, or a simple search.

<!-- before and now: start -->
| Questions | Start: no search | Start: simple search | Now | Hidden questions, second and last use |
|---|---|---|---|---|
| Right answers | 53/110 | 46/110 | 77/110 | 32/55 |
| Likely range, in 100 | 39.1 to 57.3 | 32.7 to 50.9 | 60.9 to 78.2 | 45.5 to 70.9 |
| Confident and wrong | 39/110 | 37/110 | 28/110 | 20/55 |
| Refused, although the documents have the answer | 21/100 | 29/100 | 7/100 | 3/50 |
| Refused, when the documents do not have the answer | 9/10 | 10/10 | 7/10 | 4/5 |

The version that answered the hidden questions has 77/110 on the daily ones. Hidden against daily: -27.3 to 3.6 points. When search found the whole rule, 22/29 hidden answers are right, and 5/20 when it did not.

| Agreement check | Code alone | Code and model (now) |
|---|---|---|
| Right, agreements that we changed ourselves | 67/72 | 67/72 |
| Right, public blank agreements | 29/47 | 35/47 |
| Changed clauses called "matches" in these files | 0 | 0 |

**New tricks still get through.** A separate reviewer (a language model that had read the code) wrote 32 new attack files, and 27 ended in a wrong "matches". Of 30 clauses changed in new words, 7 were called "matches".
<!-- before and now: end -->

- The gain over both starting points is more than luck. The hidden score is lower, and that gap can be luck.
  The first use of the hidden questions, before phase 9, also gave 32 of 55.
- The public agreements were looked at again and again while the check was built, so their score is not a fresh test.
  The run with the model is older than the attack tests. Code alone gives the same counts after them.
- All tables, with ranges and groups: [docs/scores.md](docs/scores.md). Every idea, kept or removed:
  [docs/ideas.md](docs/ideas.md).

**How the labels were made.** Labels were drafted by a language model from the official sources. Each label quotes its
source, and code checks every quote.

<!-- label check: start -->
I checked a random sample of 30 labels by hand and agreed with 23. Of 5 more from two kinds that came later, I agreed with 2.
<!-- label check: end -->

The rejected rows were made again, and the daily questions and the labels of real agreements were read again for the
same mistake. A second model from another maker marks the answers, and it makes mistakes too. Old mistakes are kept as
tests in `tests/` and `evals/review_cases.json`, so they cannot come back without being seen.

## How it works

```mermaid
flowchart LR
    U[Your PDF] --> C[Code compares<br>eight clauses]
    C --> R[Results, marked on<br>your own pages]
    C -.->|not sure, app only| M[Local language model:<br>may only say differs]
    M -.-> R
    Q[Question, app only] --> S[(Database:<br>closest 50 pieces)]
    S --> K[Reranker<br>keeps 8]
    K --> W[Local language model<br>answers and proves]
    W --> P[Code checks<br>every quote]
```

- **Code compares the numbers, never a model.** 3%, 45 days and 5 years are read and compared by plain Python.
- **The online page runs the same Python inside the browser** (with Pyodide). A test compares it with the computer in
  every pull request.
- **Every quote in an answer is checked word for word** against the official text. If it cannot be proven, the answer
  is "I am not sure".
- **No paid service.** The models run on one laptop with an 8 GB graphics card.

Built with Python, FastAPI, PostgreSQL (pgvector and BM25), llama.cpp, Ollama, React for the app, and plain HTML, CSS
and JavaScript for the online page. More pictures: [docs/design.md](docs/design.md).

## Run it

You need Git and Docker.

```
git clone https://github.com/MAYANK25K/rera-agreement-checker.git
cd rera-agreement-checker
docker compose up -d
```

Open http://127.0.0.1:8000 and upload `evals/agreements/made/made-04.pdf`. Two clauses in it were changed.
This is the check by code alone. The app has a simpler look than the online page. Questions, and the model step of the check, need model servers on your computer:
[docs/run.md](docs/run.md).

## Five things that broke

1. **The answer key was wrong.** I rejected 7 of the first 30 labels. Most quotes were real, but proved only a part of
   the answer. Now a quote must prove every fact ([fix 4](docs/fixes.md#4-quotes-proved-only-a-part-of-the-label)).
2. **The judge liked "I did not find this".** It passed answers that only refused, although the documents had the
   answer. Code decides these first now, and our first score fell from 66 to 53 of 110
   ([fix 8](docs/fixes.md#8-the-judge-passed-answers-that-only-said-not-found)).
3. **A bad file looked like a bad model.** The first reranker file made search worse than no reranker. The model was
   fine, the converted file was broken. With a good file the order score (MRR) went from 0.318 to 0.464
   ([fix 24](docs/fixes.md#24-a-bad-model-file-looked-like-a-bad-model)).
4. **A right clause in white letters counted as present.** The text inside a PDF does not say what a person sees. Now
   each page is drawn and compared with its text
   ([fix 63](docs/fixes.md#63-hidden-text-made-a-missing-clause-look-fine)).
5. **Our own attacks said "safe", a fresh reviewer said no.** We had stopped all but one of our attack files. Then 27 of
   32 new ones got through ([fix 67](docs/fixes.md#67-new-attacks-by-a-separate-reviewer-most-of-them-got-through)).

## What is not good yet

- **"Matches" is not a promise.** Another sentence can change a clause in words that the code does not know. After
  changes made for the 32 new attacks, 12 of them still work. Read the whole agreement.
- **About three in ten daily answers are not right, and more of the hidden ones.** A real quote can still be the wrong
  rule.
- **Search is the wall.** The whole rule reaches the model for 51 of 98 daily questions that have one. Nothing we
  tried helped by more than luck. Even with the right text always first, only 81 of 110 answers are right.
- **An old rule can still win** against the rule that replaced it, and when two official papers disagree, only 4 of 10
  answers are right.
- **It refuses too little.** It refused 7 of 10 questions that the documents do not answer. The simple search refused
  all 10.
- **Scanned agreements are not read.** A PDF without text is refused, and a page without text is named in the result.
  We tried to read one from its page pictures, and only 2 of 8 results stayed the same.
- **Marathi pages are not read.** This is future work.
- **No lawyer or broker has tried it**, and no real user has voted on a result.
- **The judge is a model.** It agrees with a second, blind marking, also by a model, on 82 of 100 answers.
- **The check is careful and says "not sure" often:** 14 of 48 clauses in the public agreements, with the model. A
  sentence placed inside a good clause can also make the model call it "differs".
- **Without a graphics card questions are too slow.** The reranker alone needs about 56 seconds for one question.
- We have 17 official papers, and the official list has more. No test agreement is a redevelopment project.

The full list is at the end of [docs/scores.md](docs/scores.md#what-is-not-good-yet-in-full).

## Documents

| Read this | To learn |
|---|---|
| [docs/guide.md](docs/guide.md) | How to use the online page, with pictures |
| [docs/design.md](docs/design.md) | How the parts fit, with diagrams |
| [docs/run.md](docs/run.md) | How to start the app, its settings, and what to do when it is slow, wrong or down |
| [docs/scores.md](docs/scores.md) | Every measured number, and [what each file does](docs/scores.md#files) |
| [docs/decisions.md](docs/decisions.md) | Why we chose what, with sources |
| [docs/fixes.md](docs/fixes.md) | What went wrong, and what we did |
| [docs/ideas.md](docs/ideas.md) | Every idea, kept or removed |

Source of all rules: Maharashtra Real Estate Regulatory Authority, https://www.maharera.maharashtra.gov.in. Every paper
with its link and date is in `data/sources.csv`. This project is not a service of MahaRERA.
