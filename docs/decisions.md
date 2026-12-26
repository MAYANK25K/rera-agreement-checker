# Decisions

Each choice has a reason, a date and a link. Newest phase at the end.

## Phase 0: tools (checked on 26 December 2026)

| Tool | Version | Why | Source |
|---|---|---|---|
| uv, Python 3.13 | `uv.lock` holds exact versions | One fast tool with a lock file | https://pypi.org/project/uv/ |
| ruff, pytest | 0.17.8, 9.2.0 | Style check and tests | https://pypi.org/project/ruff/ , https://pypi.org/project/pytest/ |
| llama.cpp | build b13718, CUDA 13.5 | Runs every candidate the same way and can keep part of a model in normal memory | https://github.com/ggml-org/llama.cpp/releases/tag/b13718 |
| PostgreSQL image | `paradedb/paradedb:0.28.4-pg18` | Has `vector` 0.8.7 and `pg_search` 0.28.4 in one database | https://hub.docker.com/r/paradedb/paradedb/tags |

## Phase 0: which local models

Laptop: RTX 4060 with 8 GB, 16 GB memory, Windows. PostgreSQL and Docker were running, and so were the
editor and a browser. Thinking was off for every model. Each model had 10 JSON cases, 10 tool cases
and 10 questions about Order 38/2022. The cases are in `evals/model_bench_cases.json`, the answers in `evals/results/`.

| Model | JSON | Tools | Questions | Of 30 | Tokens per second | Seconds to read 4,000 tokens, first / second run | Memory used, GB | Memory left, GB | Graphics memory in use, GB |
|---|---|---|---|---|---|---|---|---|---|
| qwen3.5-9b-q4 | 10 | 10 | 9 | 29 | 40.7 | 3.7 / 3.3 | 5.9 | 1.0 | 6.1 |
| gemma-4-12b-q4 | 10 | 10 | 9 | 29 | 13.4 | 8.8 / 8.4 | 7.7 | 0.3 | 6.9 |
| qwen3.5-4b-q4 | 9 | 10 | 9 | 28 | 51.8 | 2.6 / 2.3 | 3.6 | 2.9 | 3.8 |
| gemma-4-26b-q4 | 10 | 9 | 8 | 27 | 26.4 | 27.5 / 10.6 | 8.1 | 0.9 | 6.9 |
| qwen4-35b-q3 | 9 | 10 | 6 | 25 | 32.1 | 33.0 / 7.9 | 9.2 | 0.3 | 7.2 |
| gemma-4-e4b-q4 | 6 | 10 | 8 | 24 | 46.5 | 1.8 / 1.6 | 3.3 | 2.7 | 3.6 |

Graphics memory includes about 0.7 GB that Windows uses. "Memory used" counts the model file that Windows keeps
in memory for speed, and Windows can take a part of it back. So it shows pressure, not an exact need.

**Choice**

- **Main model: Qwen3.5 9B (4-bit).** It fits fully on the graphics card, is fast, and shares the best score.
- **Fast model: Qwen3.5 4B (4-bit).** It needs much less graphics memory and was only one case behind. It does not fit next to the main model, so only one of them runs at a time.
- **Judge: Gemma 4 12B (4-bit).** It comes from another maker than the main model and shares the best score. It is slow and fills the memory, but it runs alone and only during tests.

**Not chosen**

- Qwen4 35B (3-bit): it runs, but it needs the most memory, is slower to start, and had the lowest question score. We saw no gain that pays for this.
- Gemma 4 26B: slower than the main model, little memory left, and no better score.
- Gemma 4 E4B: it wrote wrong numbers in the JSON cases. Numbers are the heart of this project.
- Not tested: Muse Glimmer 1.5 30B, because all its weights work for every word and most of them do not fit on the card. Qwen3.6 35B, because its size is close to Qwen4 and the bigger models showed no gain here. Inkling 2 Mini, because its page recommends 32 GB of graphics memory.

**What this does not prove**

- 30 cases are too few to rank the top models. They can only rule a model out.
- The large models might do better with thinking on or with a 4-bit file. We did not test that. If the main model is too weak in a later phase, this is the first thing to try.
- Every model failed "Is a shortage of workers force majeure?". Five of six replied only NOT FOUND, although the definition in the Act is a closed list. The prompt may push them there. We come back to this when we build the answers.

Embedding and reranker models are tested on our own search questions in the search phases.

Model pages, all Apache 2.0: https://huggingface.co/unsloth/Qwen3.5-9B-GGUF , https://huggingface.co/unsloth/Qwen3.5-4B-GGUF ,
https://huggingface.co/unsloth/gemma-4-12B-it-qat-GGUF , https://huggingface.co/unsloth/gemma-4-26B-A4B-it-qat-GGUF ,
https://huggingface.co/unsloth/gemma-4-E4B-it-qat-GGUF , https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF
