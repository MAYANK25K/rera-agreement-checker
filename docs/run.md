# How to run it

To only check an agreement you need none of this: use the online page, see [guide.md](guide.md). This page is about the app
on your own computer, which also answers questions.

![The first screen of the app, with the part for questions](pictures/app.png)

The result looks like the one of the online page, so [guide.md](guide.md) explains it. Below the list the app also says
what made the check, and asks if the result was right.

You need `uv` and Node.js. Run these in the project folder. The check itself needs no database, no model and no graphics card. If a chat server at `LLM_URL` (standard: http://127.0.0.1:8080/v1) runs the model in `ANSWER_MODEL` (standard: Qwen3.5-9B-Q4_K_M.gguf), this model also reads the clauses that code is not sure about. Then a check can take up to a minute, and the model step is stopped after two. With any other model the check is made by code alone.

```
uv sync
npm --prefix web ci
npm --prefix web run build
uv run uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000. Build the page before you start the app, because the app looks for `web/dist` only at its start. http://127.0.0.1:8000/health says `ok` when the app runs.

To change the page and see it at once, keep the app running and start `npm --prefix web run dev` in a second window. It prints its own address.

Without the page: `curl -H "Content-Type: application/pdf" --data-binary @evals/agreements/made/made-05.pdf http://127.0.0.1:8000/check`

Only PDFs with text are read. A PDF where no page has text (a scan) is refused with status 422; a page without text in
an otherwise readable PDF is named in the result. So is a page with words that we cannot read, such as a picture of
words, and then the clauses are "not sure" at best (only the list of amenities can still say "matches"). A clause that
stands only in hidden text is "not sure" too.

Questions about the rules (`POST /ask`, and the question part of the page) need more than the check: the database
(`docker compose up -d db`, with the pieces stored by `uv run python -m app.db`), Ollama with `qwen3-embedding:0.6b`,
the reranker on port 8081 and the answer model on port 8080. If one of them is missing, the page says so and gives no
answer.

```
curl -H "Content-Type: application/json" -d '{"question": "What is the GST rate on a flat?"}' http://127.0.0.1:8000/ask
```

Tests: `uv run pytest` and `npm --prefix web test`. GitHub runs both for every pull request.

## The online page

A static page that checks a PDF inside the browser, and a second page with recorded results and scores. It needs no model and no database. `.github/workflows/demo.yml` puts it on https://mayank25k.github.io/rera-agreement-checker/ after every merge. To open it on your own computer:

```
uv run python -m evals.demo_page
uv run python -m http.server 8090 -d web/dist-demo
```

The first build loads Python for browsers and a PDF library, about 9 MB, into `web/downloads/`. It needs no Node.js. Then open http://127.0.0.1:8090. Make the page again after a result file changes.

## With Docker, one command

```
docker compose up -d
```

This starts the app and the database, and a step named `rules` that stores the rules in the database and ends. The app is at http://127.0.0.1:8000. If that port is in use, set `APP_PORT`. The check needs no database and no model, so it also works when they are down. After a change of the code, add `--build`.

Questions also need the models. They run on the computer itself and not in Docker: Ollama with `qwen3-embedding:0.6b` (port 11434), the answer model (port 8080) and the reranker (port 8081). Start Ollama before `docker compose up`, because `rules` needs it. Until all rules are stored, the page says that it cannot open them.

```
docker compose logs rules
docker compose run --rm rules
```

The first command shows how the step ended; its last line must end with "pieces got a vector". The second one runs the step again, for example when Ollama was off.

Inside a container 127.0.0.1 is the container, so the app reaches the models at `host.docker.internal`. The names `LLM_URL`, `EMBED_URL` and `RERANK_URL` in `.env` are for an app without Docker. For the app in Docker use `DOCKER_LLM_URL`, `DOCKER_EMBED_URL` and `DOCKER_RERANK_URL`.

## Settings

They are environment variables, and `.env.example` lists them. `docker compose` reads `.env` by itself. Without Docker use `uv run --env-file .env uvicorn ...`. When a setting is empty or wrong, the app does not start and names the setting, but never shows its value.

| Setting | Default | What happens above it |
|---|---|---|
| `MAX_MB` | 20 | The file is refused. The page has the same number in `web/src/words.js` |
| `MAX_PAGES` | 200 | The file is refused |
| `MAX_SECONDS` | 30 | The check is stopped |
| `CHECKS_PER_MINUTE` | 10 | New files are refused for up to a minute, and the header `Retry-After` says how long. A refused file does not count. All users share this number |
| `QUESTIONS_PER_MINUTE` | 10 | The same for questions to the page, with their own count. An empty question does not count |
| `POSTGRES_HOST` | `127.0.0.1` | Not a limit: where the database is. In Docker it is always the service `db` |
| `FEEDBACK_FILE` | `feedback.csv` | Not a limit: where the votes of users are stored. In Docker it is a volume |

The model step has its own limit, `MODEL_SECONDS` in `app/check.py` (120 seconds). After that the user gets the result of code. A question has `ANSWER_SECONDS` in `app/question.py` (300 seconds). After that the user gets status 504. The work on the given-up question goes on until it ends, so the next question can be slow too.

One PDF is read at a time. A second one waits up to `MAX_SECONDS`, and then gets the message to try again. The model step does not hold up the next user.

## Reading the log

`docker compose logs app`, or the window where the app runs. Each upload gives one line:

```
check id=0c249491 status=200 bytes=34526 pages=18 labels=matches:6,differs:2 seconds=0.3
```

This line is from an older run; drawing the pages makes a check slower now. The same id is in the answer and in its header `X-Request-Id`. Lines that start with `trace` and have this id show each step: the reading of the PDF, and each reply of the model with its time and size. The log never holds text of an agreement.

Each question gives one line, also when it works, and has its id in the same places:

```
ask id=5f0c2a91 status=200 result=answered quotes=2 seconds=23.1
```

`result` is `answered`, `not-found`, `not-sure`, or `none` when there was no answer. `problem` names the kind of an error. The `trace` lines show how many searches were made and the size of each reply of the model. The log never holds the question or the answer.

## Votes of users

Under a result and under an answer the user can say if it was right. A vote holds the date, the id, the clause (for a check) and one of four fixed reasons, and no text of the user. The reasons for an answer have other words, so the list shows what the vote is about. The question is not stored, so a thumbs down for an answer says what kind of thing is wrong, but not for which question. Each check and each answer takes three votes at most, and none after a restart of the app. `uv run python -m evals.check_feedback` writes the thumbs down into `feedback-to-check.csv`. Put `yes` or `no` into the column `real`. Only a checked `yes` becomes a new test case, with a made agreement.

In Docker, copy the votes out first:

```
docker compose cp app:/feedback/feedback.csv feedback.csv
```

## When something is not right

**Down**
1. Open http://127.0.0.1:8000/health. It must say `ok`.
2. `docker compose ps` shows what runs. `docker compose logs app` shows a wrong setting by name.
3. `docker compose up -d app` starts the app again. This does not touch the database.

**Slow**
1. Look at `seconds` and `pages` in the log. Reading draws every page, and that takes most of the time without a model: about 2 seconds for a made agreement (timed by hand on two files, not in a results file). The `trace` lines show the seconds of each model reply.
2. Status 504 means that `MAX_SECONDS` was reached. 503 means that another check was running. 429 means too many checks or questions in a minute.
3. If every check is slow, the computer is busy with something else. `docker stats` shows the containers.

**Questions are down, and the check works**
1. Read the message on the page, and `problem` in the line of the log that starts with `ask`.
2. "The language model is not running": open http://127.0.0.1:8080/v1/models. It must name the model in `ANSWER_MODEL`. Another model counts as off, because it was not measured.
3. "We cannot open our collection of the rules": `docker compose ps` must show the database, and the rules must be stored (`docker compose logs rules`, or run `uv run python -m app.db` without Docker).
4. "A program that we need for the answer did not reply": Ollama (port 11434), the reranker (8081) or the answer model (8080) stopped. Start it again. The app can keep running.
5. Only in Docker: `docker compose exec app python -c "import urllib.request as u; print(u.urlopen('http://host.docker.internal:8080/v1/models').status)"` must print 200.

**Questions are slow**
1. Look at `seconds` in the `ask` line. Half of the measured answers took 23 seconds, one in ten more than 100, and the longest 250 (`evals/results/phase-7-answers-search.json`).
2. More than one search in the `trace` lines means that the first rules did not fit, so the model answered again.
3. All questions share one graphics card. `nvidia-smi` shows if something else uses it. Status 504 means that `ANSWER_SECONDS` was reached, and 429 too many questions in a minute.

**An answer is wrong**
1. Open the links of its quotes. The quotes are checked word for word, but a model writes the sentences above them, and they can be wrong.
2. Ask the same question again with `curl` (see above), and read the trace with its id.

**Wrong result**
1. Read the quote and the reason of the clause in the result, then the rules in `app/clause_rules.py`.
2. Run `uv run python -m evals.check_agreements`, and `uv run python -m evals.make_attacks` followed by `uv run python -m evals.check_attacks code-only`. Compare the new files in `evals/results/` with the ones in Git. "Not sure" with a page named can be right: the page may hold hidden words or words in a picture.
3. Status 500 names the kind of error in the log. The text of the error is left out, because it can hold private text. Repeat it with a made agreement to see more.

## Going back to the last good version

Before an update, keep the image that works:

```
docker tag rera-agreement-checker:latest rera-agreement-checker:last-good
```

To go back:

```
docker tag rera-agreement-checker:last-good rera-agreement-checker:latest
docker compose up -d --no-build app
```

Without a kept image, build an older commit. `git log --oneline main` lists them.

```
git switch --detach <commit>
docker compose up -d --build app
git switch main
```

The app stores only the votes, in their own volume, so going back loses no data. `docker compose down -v` would delete the votes and the database. An older commit from before the `Dockerfile` has no app in `compose.yaml`; start it with `uvicorn` as above.
