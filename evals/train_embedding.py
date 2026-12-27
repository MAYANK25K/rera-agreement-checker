"""Trains the embedding model on our own questions, and searches with it before and after.

Run by hand on the card: python -m evals.train_embedding search NAME PIECES | train PIECES [SMALL].
"search" saves the first 50 pieces per test question for evals/compare_late.py; NAME is base or trained.
SMALL trains on 200 rows for ten steps. Only a thin addition (LoRA) is trained, the model stays as it is.
"""

import sys

from app.search import TASK
from evals.check_labels import read_rows
from evals.compare_rerank import RESULTS, read_json, write_json
from evals.late_search import first_pieces
from evals.make_links import searched_pieces
from evals.run import EVALS
from evals.training_data import DATA

# 0.6B weights, Apache 2.0: https://huggingface.co/Qwen/Qwen3-Embedding-0.6B
MODEL = "Qwen/Qwen3-Embedding-0.6B"
OUT = EVALS.parent / "data" / "models" / "embedding-lora"
QUERY = f"Instruct: {TASK}\nQuery:"
# Closer than this to a test question in meaning: out. The check by words cannot see a translation.
CLOSE = 0.85
RANK, LONGEST = 16, 768
SETTINGS = {
    "num_train_epochs": 2,
    "per_device_train_batch_size": 32,
    "learning_rate": 1e-4,
    "warmup_steps": 0.1,
    "bf16": True,
    "logging_steps": 5,
    "seed": 0,
}


def load(name, device="cuda"):
    from sentence_transformers import SentenceTransformer

    source = str(OUT) if name == "trained" else MODEL
    model = SentenceTransformer(source, device=device, model_kwargs={"dtype": "bfloat16"})
    model.max_seq_length = LONGEST
    return model


def search(name, path):
    """The first 50 pieces per test question, in the same form as evals/late_search.py saves them."""
    model, pieces = load(name), searched_pieces(path)
    questions = read_rows(EVALS / "questions.csv")
    texts = model.encode([p["text"] for p in pieces], batch_size=8)
    asked = model.encode([r["question"] for r in questions], prompt=QUERY)
    scores, ids = model.similarity(asked, texts).tolist(), [p["id"] for p in pieces]
    rows = [
        {"id": r["id"], "found": first_pieces(s, ids)}
        for r, s in zip(questions, scores, strict=True)
    ]
    write_json(RESULTS / f"phase-10-embedding-{name}.json", {"model": MODEL, "rows": rows})


def with_hard_wrong(model, rows, pieces, tests):
    """Each question with its piece and the closest piece that does not hold its quote. Two pieces with
    the same words would teach nonsense, so a wrong piece may not contain the quote."""
    asked = model.encode([r["question"] for r in rows], prompt=QUERY)
    near_test = model.similarity(asked, model.encode(tests, prompt=QUERY)).max(dim=1).values
    scores = model.similarity(asked, model.encode([p["text"] for p in pieces], batch_size=8))
    by_id, out = {p["id"]: p["text"] for p in pieces}, []
    for row, near, line in zip(rows, near_test.tolist(), scores.tolist(), strict=True):
        if near >= CLOSE:
            continue
        order = first_pieces(line, list(by_id))
        wrong = [i for i in order if i != row["piece"] and row["quote"] not in by_id[i]]
        anchor, right = row["question"], by_id[row["piece"]]
        out.append({"anchor": anchor, "positive": right, "negative": by_id[wrong[0]]})
    print(
        f"{len(rows) - len(out)} of {len(rows)} questions dropped: too close to a test in meaning"
    )
    return out


def training_sets(model, path, small):
    """The rows for training and validation, which come from different pieces."""
    pieces, saved = searched_pieces(path), read_json(DATA)["rows"]
    tests = [r["question"] for r in read_rows(EVALS / "questions.csv")]
    most = 200 if small else None
    sides = {}
    for side in ("training", "validation"):
        rows = [r for r in saved if r["side"] == side][:most]
        sides[side] = with_hard_wrong(model, rows, pieces, tests)
    print("one row:", sides["training"][0])
    return sides


def arguments(small):
    from sentence_transformers import SentenceTransformerTrainingArguments

    steps = 10 if small else -1
    return SentenceTransformerTrainingArguments(
        str(OUT), prompts={"anchor": QUERY}, eval_strategy="epoch", max_steps=steps, **SETTINGS
    )


def train(path, small=None):
    from datasets import Dataset
    from peft import LoraConfig
    from sentence_transformers import SentenceTransformerTrainer
    from sentence_transformers.sentence_transformer import losses

    model = load("base")
    data = {k: Dataset.from_list(v) for k, v in training_sets(model, path, small).items()}
    model.add_adapter(LoraConfig(r=RANK, lora_alpha=2 * RANK, target_modules="all-linear"))
    # The cached loss compares 32 questions at once but holds only 4 texts in memory at a time.
    loss = losses.CachedMultipleNegativesRankingLoss(model, mini_batch_size=4)
    SentenceTransformerTrainer(
        model,
        arguments(small),
        train_dataset=data["training"],
        eval_dataset=data["validation"],
        loss=loss,
    ).train()
    model.save_pretrained(str(OUT))


if __name__ == "__main__":
    {"search": search, "train": train}[sys.argv[1]](*sys.argv[2:])
