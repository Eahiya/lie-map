"""Scores for labelled headlines. Standard library only, so every number can be checked by hand."""
import random
from collections import Counter

STANCES = ["repeats", "reports-neutrally", "questions-or-debunks", "unrelated"]


def confusion(truth: list[str], pred: list[str]) -> dict[str, dict[str, int]]:
    out = {t: Counter() for t in dict.fromkeys([*[s for s in STANCES if s in truth], *truth])}
    for t, p in zip(truth, pred, strict=True):
        out[t][p] += 1
    return {t: dict(c) for t, c in out.items()}


def per_class(truth: list[str], pred: list[str], label: str) -> dict:
    """Precision is None when the label was never predicted, and recall is None when it never occurs."""
    tp = sum(t == p == label for t, p in zip(truth, pred, strict=True))
    said, real = pred.count(label), truth.count(label)
    return {"precision": tp / said if said else None, "recall": tp / real if real else None,
            "f1": 2 * tp / (said + real) if said + real else None, "n": real, "predicted": said}


def macro_f1(truth: list[str], pred: list[str], labels: list[str] = STANCES) -> float:
    """Mean F1 over the classes that occur in the truth. A class that is never found scores 0, not 'missing'."""
    present = [x for x in labels if x in truth]
    return sum(per_class(truth, pred, x)["f1"] for x in present) / len(present)


def interval(truth: list[str], pred: list[str], score, rounds: int = 1000, seed: int = 0) -> tuple[float, float]:
    """95% bootstrap range over headlines."""
    rng, n = random.Random(seed), len(truth)
    values = []
    for _ in range(rounds):
        idx = [rng.randrange(n) for _ in range(n)]
        values.append(score([truth[i] for i in idx], [pred[i] for i in idx]))
    values.sort()
    return values[int(0.025 * rounds)], values[int(0.975 * rounds)]


def relevance(labels: list[str]) -> list[str]:
    return ["unrelated" if x == "unrelated" else "relevant" for x in labels]
