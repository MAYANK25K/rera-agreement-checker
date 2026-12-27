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

Tests: `uv run pytest` and `npm --prefix web test`.
