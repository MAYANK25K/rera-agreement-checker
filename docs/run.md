# How to run it

You need `uv` and Node.js. Run these in the project folder. The check itself needs no database, no model and no graphics card.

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
