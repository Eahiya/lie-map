"""Score the frozen headline rules on hand-labelled claims they have never seen.

usage: python -m packages.evaluation.evaluate
Writes docs/evaluation.json, which the Methods page reads, and the scores in docs/model-card.md. No number is typed by hand.
"""
import hashlib
import json
from pathlib import Path

from packages.analysis.normalise import ROOT
from packages.evaluation.label import LABELS, PAIRS, read_labels, read_pairs
from packages.evaluation.metrics import STANCES, confusion, interval, macro_f1, per_class, relevance

DEV = Path(__file__).parent / "dev-labels" / "headlines.csv"
OUT = ROOT / "docs" / "evaluation.json"
CARD = ROOT / "docs" / "model-card.md"
RULE_FILES = ["packages/analysis/stance.py", "packages/analysis/cues.py", "packages/analysis/models.py"]
MIN_LABELS = 200
#: The most common stance in the development claims, so the baseline has not seen the test claims either.
MAJORITY = "questions-or-debunks"
TEST_CLAIMS = {
    "dolphins": ("Dolphins returned to the canals of Venice during lockdown", "Dolphins returned to the canals of Venice."),
    "lions": ("Russia released lions onto the streets to keep people indoors", "Russia released lions onto the streets."),
    "microchip": ("COVID-19 vaccines contain microchips", "The coronavirus vaccine contains a microchip."),
    "haarp": ("HAARP caused the 2023 Turkey earthquake", "HAARP caused the earthquake in Turkey."),
}


def rules_hash() -> str:
    return hashlib.sha256(b"".join((ROOT / f).read_bytes() for f in RULE_FILES)).hexdigest()[:12]


def predict_with_rules(pairs: list[dict]) -> list[dict]:
    from packages.analysis.models import Models
    from packages.analysis.stance import Thresholds, classify

    models, out = Models(), {}
    for claim_id in {p["claim_id"] for p in pairs}:
        mine = [p for p in pairs if p["claim_id"] == claim_id]
        for p, s in zip(mine, models.signals([p["title"] for p in mine], TEST_CLAIMS[claim_id][1]), strict=True):
            v = classify(p["title"], s, Thresholds())
            out[p["id"]] = {"stance": v.stance, "review": v.needs_review}
    return [out[p["id"]] for p in pairs]


def _round(x):
    if isinstance(x, float):
        return round(x, 3)
    if isinstance(x, dict):
        return {k: _round(v) for k, v in x.items()}
    return [_round(v) for v in x] if isinstance(x, (list, tuple)) else x


def score(truth: list[str], pred: list[str]) -> dict:
    base = [MAJORITY] * len(truth)
    return {"n": len(truth), "macro_f1": macro_f1(truth, pred), "range_95": interval(truth, pred, macro_f1),
            "majority_baseline": {"label": MAJORITY, "macro_f1": macro_f1(truth, base)}}


def report(pairs: list[dict], labels: dict[str, str], predict=predict_with_rules) -> dict:
    done = [p for p in pairs if p["id"] in labels]
    out = {"needed": MIN_LABELS, "sampled": len(pairs), "labelled": len(done),
           "claims": {c: {"claim": next(p["claim"] for p in pairs if p["claim_id"] == c),
                          "sampled": sum(p["claim_id"] == c for p in pairs), "labelled": sum(p["claim_id"] == c for p in done)}
                      for c in dict.fromkeys(p["claim_id"] for p in pairs)}}
    if len(done) < MIN_LABELS:
        return {"status": "waiting-for-labels", **out}
    result = predict(done)
    rows = [(p, labels[p["id"]], r) for p, r in zip(done, result, strict=True) if labels[p["id"]] != "unclear"]
    truth, pred = [t for _, t, _ in rows], [r["stance"] for *_, r in rows]
    rt, rp = relevance(truth), relevance(pred)
    real_repeats = [r for _, t, r in rows if t == "repeats"]
    out |= {
        "status": "scored", "undecidable": len(done) - len(rows),
        "stance": {**score(truth, pred), "per_class": {s: per_class(truth, pred, s) for s in STANCES if s in truth},
                   "confusion": confusion(truth, pred)},
        "relevance": {**per_class(rt, rp, "relevant"), "total": len(rt),
                      "keyword_baseline": per_class(rt, ["relevant"] * len(rt), "relevant")},
        "repeats_sent_to_a_person": {"n": len(real_repeats), "flagged": sum(r["review"] for r in real_repeats)},
        "by_claim": {}, "by_language": {},
    }
    for key, group in (("by_claim", lambda p: p["claim_id"]), ("by_language", lambda p: "English" if p["lang"] == "en" else "Other")):
        for g in dict.fromkeys(group(p) for p, *_ in rows):
            sub = [(t, r["stance"]) for p, t, r in rows if group(p) == g]
            out[key][g] = score([t for t, _ in sub], [r for _, r in sub])
    return _round(out)


def scores_markdown(out: dict) -> str:
    if out["status"] != "scored":
        return (f"**Not measured yet.** {out['labelled']} of {out['sampled']} headlines are labelled. "
                f"Scores need at least {out['needed']}.")
    s, r, show = out["stance"], out["relevance"], lambda x: "none" if x is None else f"{x:.2f}"
    lines = [] if out["rules_unchanged_since_sampling"] else ["**The rules changed after sampling, so this is not a clean test.**", ""]
    lines += ["| Stance | Macro F1 | 95% range | Majority baseline | n |", "|---|---|---|---|---|"]
    groups = [("All", s), *((out["claims"][k]["claim"], v) for k, v in out["by_claim"].items()), *out["by_language"].items()]
    lines += [f"| {n} | {show(g['macro_f1'])} | {show(g['range_95'][0])} to {show(g['range_95'][1])} | "
              f"{show(g['majority_baseline']['macro_f1'])} | {g['n']} |" for n, g in groups]
    lines += ["", "| Class | Precision | Recall | F1 | n |", "|---|---|---|---|---|"]
    classes = [*s["per_class"].items(), ("relevant (rules)", {**r, "n": r["total"]}),
               ("relevant (keywords only)", {**r["keyword_baseline"], "n": r["total"]})]
    lines += [f"| {k} | {show(c['precision'])} | {show(c['recall'])} | {show(c['f1'])} | {c['n']} |" for k, c in classes]
    cols = [*STANCES, "unclear"]
    lines += ["", f"Confusion matrix, n = {s['n']}. Rows are the person's label, columns are the rules'.", "",
              "| | " + " | ".join(cols) + " |", "|---" * (len(cols) + 1) + "|"]
    lines += [f"| {t} | " + " | ".join(str(row.get(c, 0)) for c in cols) + " |" for t, row in s["confusion"].items()]
    return "\n".join([*lines, "", f"{out['undecidable']} headlines were left out because the person could not tell from the headline."])


def fill_card(card: str, out: dict) -> str:
    start, end = "<!-- scores:start -->", "<!-- scores:end -->"
    head, rest = card.split(start)
    return f"{head}{start}\n{scores_markdown(out)}\n{end}{rest.split(end)[1]}"


def main():
    out = report(read_pairs(PAIRS), read_labels(LABELS))
    frozen = json.loads((PAIRS.parent / "sample.json").read_text())["rules_hash"]
    out["rules_unchanged_since_sampling"] = frozen == rules_hash()
    OUT.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n")
    CARD.write_text(fill_card(CARD.read_text(encoding="utf8"), out), encoding="utf8")
    print(scores_markdown(out))
    if not out["rules_unchanged_since_sampling"]:
        print("WARNING: the rules changed after the test set was drawn, so these scores are not a clean test.")


if __name__ == "__main__":
    main()
