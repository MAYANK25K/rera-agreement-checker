# How to run it

You need `uv` and Node.js. Run these in the project folder. The check itself needs no database, no model and no graphics card. If a chat server at `LLM_URL` (standard: http://127.0.0.1:8080/v1) runs the model in `ANSWER_MODEL` (standard: Qwen3.5-9B-Q4_K_M.gguf), this model also reads the clauses that code is not sure about. Then a check can take up to a minute. With any other model the check is made by code alone.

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
an otherwise readable PDF is named in the result.

Questions about the rules (`POST /ask`, and the question part of the page) need more than the check: the database
(`docker compose up -d db`, with the pieces stored by `uv run python -m app.db`), Ollama with `qwen3-embedding:0.6b`,
the reranker on port 8081 and the answer model on port 8080. If one of them is missing, the page says so and gives no
answer.

```
curl -H "Content-Type: application/json" -d '{"question": "What is the GST rate on a flat?"}' http://127.0.0.1:8000/ask
```

Tests: `uv run pytest` and `npm --prefix web test`.
