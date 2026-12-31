"""Check the headline rules on the development labels, one claim held out at a time.

usage: python -m packages.evaluation.dev_check
Thresholds are chosen on the other claims, then scored on the held-out one. These labels were made by Claude and the
word list was written after reading many of these headlines, so this is a development check and not an accuracy claim.
"""
import csv
import json
import re
from collections import Counter
from itertools import product
from pathlib import Path
from urllib.parse import unquote, urlsplit

from packages.analysis.models import Models
from packages.analysis.normalise import ROOT
from packages.analysis.stance import Thresholds, classify

LABELS = ["repeats", "reports-neutrally", "questions-or-debunks", "unrelated"]
STATEMENTS = {"pentagon": "There was an explosion near the Pentagon.", "5g": "5G causes the coronavirus.",
              "note2000": "The 2000 rupee note has a GPS chip."}
GRID = [Thresholds(relevant=r, debunk=d, min_similarity=m)
        for r, d, m in product((0.5, 0.7, 0.9), (0.3, 0.5, 0.7), (0.76, 0.78, 0.80))]


def slug(url: str) -> str:
    parts = [x for x in unquote(urlsplit(url).path).split("/") if x]
    return re.sub(r"[-_.+]", " ", max(parts, key=len)) if parts else ""


def f1(truth, pred, label):
    tp = sum(t == p == label for t, p in zip(truth, pred, strict=True))
    return 2 * tp / (truth.count(label) + pred.count(label)) if tp else 0.0


def macro_f1(truth, pred):
    present = [x for x in LABELS if x in truth]
    return sum(f1(truth, pred, x) for x in present) / len(present)


def main():
    with (Path(__file__).parent / "dev-labels" / "headlines.csv").open(encoding="utf8") as f:
        rows = list(csv.DictReader(f))
    models, by_claim = Models(), {}
    for claim, statement in STATEMENTS.items():
        mine = [r for r in rows if r["claim"] == claim]
        texts = [r["title"] or slug(r["url"]) for r in mine]
        signals = models.signals(texts, statement)
        by_claim[claim] = ([r["label"] for r in mine],
                           {g: [classify(t, s, g).stance for t, s in zip(texts, signals, strict=True)] for g in GRID})
    result, confusion = {}, {x: Counter() for x in LABELS}
    for claim, (truth, preds) in by_claim.items():
        others = [v for k, v in by_claim.items() if k != claim]
        best = max(GRID, key=lambda g: sum(macro_f1(t, p[g]) for t, p in others))
        pred = preds[best]
        for t, p in zip(truth, pred, strict=True):
            confusion[t][p] += 1
        def yes(xs):
            return ["yes" if x != "unrelated" else "no" for x in xs]
        result[claim] = {
            "n": len(truth), "stance_macro_f1": round(macro_f1(truth, pred), 2),
            "stance_macro_f1_majority_baseline": round(macro_f1(truth, ["questions-or-debunks"] * len(truth)), 2),
            "relevance_f1": round(f1(yes(truth), yes(pred), "yes"), 2),
            "relevance_f1_keyword_baseline": round(f1(yes(truth), ["yes"] * len(truth), "yes"), 2),
            "thresholds": vars(best)}
    shipped = {c: round(macro_f1(t, [*p[Thresholds()]]), 2) for c, (t, p) in by_claim.items()}
    out = {"warning": __doc__.split("\n\n")[1].split("\n", 1)[1], "held_out": result, "confusion_true_to_predicted": confusion,
           "stance_macro_f1_with_shipped_thresholds": shipped}
    (ROOT / "docs" / "phase2-dev-check.json").write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
