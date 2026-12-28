"""Puts the best pieces on top: a reranker reads the question together with each piece and scores the pair.

Search (app/search.py) compares two separate vectors, so it can only guess. A reranker reads both
texts at once, which is slower but sharper. It runs only on the 50 pieces that search returned.
rerank() is plain Python and takes any scorer. Two scorers: a llama-server started with --reranking
(a GGUF file; Qwen3-Reranker-0.6B is the default since phase 5), and sentence-transformers CrossEncoder.
"""

from app.llm import post


def server_scorer(url):
    """A scorer that asks llama-server (/v1/rerank, texts form) for one score per text."""

    def score(question, texts):
        reply = post(url, {"query": question, "texts": texts})
        scores = [0.0] * len(texts)
        # The server sorts best first and says which input each score belongs to.
        for item in reply:
            scores[item["index"]] = item["score"]
        return scores

    return score


def cross_encoder_scorer(name, device="cpu"):
    """A scorer for a Hugging Face model, with the model's own prompt. Loads on the first call.
    float32 on purpose: Qwen3 loads as bfloat16 by default, and one question took 662 s that way."""
    import torch
    from sentence_transformers import CrossEncoder

    model = CrossEncoder(name, device=device, model_kwargs={"dtype": torch.float32})
    return lambda question, texts: [float(s) for s in model.predict([(question, t) for t in texts])]


def rerank(question, pieces, scorer, keep=None):
    """The pieces best score first, each with its `rerank_score`. A tie keeps the search order,
    because sorted() is stable. `keep` cuts the list after sorting."""
    if not pieces:
        return []
    scores = scorer(question, [piece["text"] for piece in pieces])
    if len(scores) != len(pieces):
        raise ValueError(f"{len(scores)} scores for {len(pieces)} pieces")
    order = sorted(range(len(pieces)), key=lambda n: scores[n], reverse=True)
    return [pieces[n] | {"rerank_score": scores[n]} for n in order][:keep]
