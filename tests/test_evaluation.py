import csv
import json
import threading
import urllib.error
import urllib.request

import pytest

from packages.evaluation import evaluate, label
from packages.evaluation.metrics import confusion, interval, macro_f1, per_class, relevance

D, N, R, U = "questions-or-debunks", "reports-neutrally", "repeats", "unrelated"


def test_scores_match_a_hand_worked_example():
    truth, pred = [D, D, D, N, N, U], [D, D, N, N, "unclear", D]
    d = per_class(truth, pred, D)
    assert (d["precision"], d["recall"], d["n"]) == (2 / 3, 2 / 3, 3)
    assert per_class(truth, pred, N) == {"precision": 0.5, "recall": 0.5, "f1": 0.5, "n": 2, "predicted": 2}
    assert macro_f1(truth, pred) == pytest.approx((2 / 3 + 0.5 + 0) / 3)
    assert confusion(truth, pred)[N] == {N: 1, "unclear": 1}


def test_a_class_never_predicted_scores_zero_and_has_no_precision():
    assert per_class([R, D], [D, D], R) == {"precision": None, "recall": 0.0, "f1": 0.0, "n": 1, "predicted": 0}
    assert macro_f1([R, D], [D, D]) == pytest.approx((0 + 2 / 3) / 2)


def test_relevance_folds_every_stance_but_unrelated():
    assert relevance([R, U, "unclear"]) == ["relevant", U, "relevant"]


def test_interval_contains_the_score_and_repeats_exactly():
    truth, pred = [D] * 30 + [N] * 10, [D] * 25 + [N] * 15
    lo, hi = interval(truth, pred, macro_f1, 200)
    assert lo <= macro_f1(truth, pred) <= hi
    assert (lo, hi) == interval(truth, pred, macro_f1, 200)


def test_no_claim_is_in_both_development_and_test():
    with evaluate.DEV.open(encoding="utf8") as f:
        dev = {r["claim"] for r in csv.DictReader(f)}
    assert dev and not dev & set(evaluate.TEST_CLAIMS)


def test_too_few_labels_gives_progress_and_no_scores():
    pairs = [{"id": str(i), "claim_id": "a", "claim": "c", "title": "t", "lang": "en"} for i in range(240)]
    out = evaluate.report(pairs, {str(i): D for i in range(199)}, predict=lambda _: pytest.fail("must not score"))
    assert out["status"] == "waiting-for-labels" and out["labelled"] == 199 and "stance" not in out


def test_report_scores_only_decidable_headlines_and_shows_sample_sizes():
    pairs = [{"id": str(i), "claim_id": "ab"[i % 2], "claim": "c", "title": "t", "lang": "en"} for i in range(210)]
    labels = {str(i): [D, N, "unclear"][i % 3] for i in range(210)}
    out = evaluate.report(pairs, labels, predict=lambda ps: [{"stance": D, "review": False} for _ in ps])
    assert out["status"] == "scored" and out["undecidable"] == 70 and out["stance"]["n"] == 140
    assert out["stance"]["majority_baseline"]["macro_f1"] == out["stance"]["macro_f1"]
    assert set(out["by_claim"]) == {"a", "b"}
    card = evaluate.fill_card("top\n<!-- scores:start -->old<!-- scores:end -->\nend", {**out, "rules_unchanged_since_sampling": True})
    assert "old" not in card and card.startswith("top") and card.endswith("end") and "n = 140" in card


@pytest.fixture
def server(tmp_path):
    pairs = tmp_path / "pairs.csv"
    pairs.write_text("id,claim_id,claim,title,lang,url,publisher,seen,translation\np1,a,Claim,Title,en,https://x.org/,x.org,2020,\n")
    s = label.make_server(pairs, tmp_path / "labels.csv", 0)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{s.server_port}", tmp_path / "labels.csv"
    s.shutdown()


def post(url, body, **headers):
    req = urllib.request.Request(url + "/label", json.dumps(body).encode(), {"Content-Type": "application/json", **headers})
    with urllib.request.urlopen(req) as r:
        return r.status


def test_labels_are_saved_replaced_and_removed(server):
    url, path = server
    post(url, {"id": "p1", "label": R})
    post(url, {"id": "p1", "label": D})
    assert label.read_labels(path) == {"p1": D}
    post(url, {"id": "p1", "label": None})
    assert label.read_labels(path) == {}


@pytest.mark.parametrize("body,headers", [
    ({"id": "p1", "label": "true"}, {}), ({"id": "nope", "label": D}, {}),
    ({"id": "p1", "label": D}, {"Origin": "https://evil.example"}), ({"id": "p1", "label": D}, {"Host": "evil.example"}),
    ({"id": "p1", "label": D}, {"Content-Type": "text/plain"}),
])
def test_bad_or_foreign_requests_change_nothing(server, body, headers):
    url, path = server
    with pytest.raises(urllib.error.HTTPError):
        post(url, body, **headers)
    assert label.read_labels(path) == {}


def test_the_labeller_never_sees_what_the_rules_said(server):
    with urllib.request.urlopen(server[0] + "/data") as r:
        pair = json.load(r)["pairs"][0]
    assert set(pair) == {"id", "claim_id", "claim", "title", "lang", "url", "publisher", "seen", "translation"}


def test_the_test_set_is_ready_to_label():
    pairs = label.read_pairs()
    assert len(pairs) >= evaluate.MIN_LABELS and len({p["id"] for p in pairs}) == len(pairs)
    assert {p["claim_id"] for p in pairs} == set(evaluate.TEST_CLAIMS)
    assert [p["title"] for p in pairs if p["lang"] != "en" and not p["translation"]] == []
    assert all(p["url"].startswith(("https://", "http://")) for p in pairs)


def test_the_rules_are_the_ones_frozen_before_sampling():
    assert json.loads((label.PAIRS.parent / "sample.json").read_text())["rules_hash"] == evaluate.rules_hash()
