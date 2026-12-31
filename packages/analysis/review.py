"""Human decisions, kept in a CSV next to the case file. A decision always beats the rules."""
import csv
from pathlib import Path

STANCES = {"repeats", "reports-neutrally", "questions-or-debunks", "unrelated", "unclear"}
FIELDS = ["id", "publisher", "seen", "title", "url", "rule_says", "suggestion", "decision", "reviewer"]


def read(path: Path) -> dict[str, dict]:
    if not path.exists():
        return {}
    with path.open(newline="", encoding="utf8") as f:
        return {r["id"]: r for r in csv.DictReader(f)}


def apply_review(articles, path: Path) -> None:
    rows = read(path)
    for a in articles:
        r = rows.get(a.id)
        if not r or not r["decision"].strip():
            continue
        decision = r["decision"].strip()
        if decision not in STANCES:
            raise ValueError(f"{path.name}: '{decision}' is not one of {sorted(STANCES)}")
        if not r["reviewer"].strip():
            raise ValueError(f"{path.name}: {a.id} has a decision but no reviewer")
        a.stance, a.decided_by, a.needs_review = decision, "person", False
        a.relevance = "unrelated" if decision == "unrelated" else "relevant"
        a.confidence, a.basis = 1, "decided by a person"


def write_queue(articles, path: Path) -> None:
    """Add new headlines that need a decision. Never removes or changes what a person or a suggestion wrote."""
    rows = read(path)
    for a in articles:
        if a.needs_review and a.id not in rows:
            rows[a.id] = {"id": a.id, "publisher": a.publisher, "seen": a.seen.isoformat(), "title": a.title, "url": a.url,
                          "rule_says": a.stance, "suggestion": "", "decision": "", "reviewer": ""}
    if rows:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", newline="", encoding="utf8") as f:
            w = csv.DictWriter(f, FIELDS, lineterminator="\n")
            w.writeheader()
            w.writerows(rows.values())
