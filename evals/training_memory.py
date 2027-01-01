"""Counts the memory that training the embedding model needs on the 8 GB card. An estimate, no model.

Run by hand: uv run python -m evals.training_memory. The sizes come from the config.json of
Qwen/Qwen3-Embedding-0.6B. Every trained number needs itself, its gradient and two numbers of the
Adam method, 4 bytes each. The room for the texts in work is not in here: only a small trial shows it.
"""

from evals.compare_rerank import RESULTS, write_json
from evals.train_embedding import RANK

ALL = 595_776_512
LAYERS, WIDTH, INNER, HEADS, KEY_HEADS, HEAD = 28, 1024, 3072, 16, 8, 128
GB = 1e9


def lora_numbers(rank):
    """LoRA adds rank x (in + out) numbers to each linear part of a layer."""
    query, key = HEADS * HEAD, KEY_HEADS * HEAD
    parts = [(WIDTH, query), (WIDTH, key), (WIDTH, key), (query, WIDTH)]
    parts += [(WIDTH, INNER), (WIDTH, INNER), (INNER, WIDTH)]
    return LAYERS * sum(rank * (a + b) for a, b in parts)


def report():
    thin = lora_numbers(RANK)
    return {
        "all_numbers": ALL,
        "lora_rank": RANK,
        "lora_numbers": thin,
        "whole_model_gb": round(ALL * 16 / GB, 2),
        "lora_gb": round((ALL * 2 + thin * 16) / GB, 2),
    }


if __name__ == "__main__":
    write_json(RESULTS / "phase-10-training-memory.json", report())
    print(report())
