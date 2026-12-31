"""The two local models, with every result cached. Both are MIT licensed and run on an ordinary processor."""
import hashlib
import json
import sqlite3
from functools import cached_property

from packages.analysis.normalise import CACHE
from packages.analysis.stance import Signals

EMBED = ("intfloat/multilingual-e5-small", "614241f622f53c4eeff9890bdc4f31cfecc418b3")
NLI = ("MoritzLaurer/mDeBERTa-v3-base-mnli-xnli", "8adb042d524ecd5c26d3e3ba0e3fbcf7e2d0864c")


class Models:
    def __init__(self):
        CACHE.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(CACHE / "models.sqlite")
        self.db.execute("create table if not exists results (key text primary key, value text not null)")

    @cached_property
    def _embedder(self):
        from sentence_transformers import SentenceTransformer
        return SentenceTransformer(EMBED[0], revision=EMBED[1], device="cpu")

    @cached_property
    def _nli(self):
        from transformers import AutoModelForSequenceClassification, AutoTokenizer
        return (AutoTokenizer.from_pretrained(NLI[0], revision=NLI[1]),
                AutoModelForSequenceClassification.from_pretrained(NLI[0], revision=NLI[1]).float().eval())

    def _cached(self, kind: str, items: list, compute, batch: int) -> list:
        keys = [hashlib.sha256(json.dumps([kind, x], ensure_ascii=False).encode()).hexdigest() for x in items]
        have = {}
        for k in set(keys):
            if row := self.db.execute("select value from results where key = ?", (k,)).fetchone():
                have[k] = json.loads(row[0])
        todo = sorted({k: x for k, x in zip(keys, items, strict=True) if k not in have}.items(), key=lambda t: len(str(t[1])))
        for i in range(0, len(todo), batch):
            part = todo[i:i + batch]
            for (k, _), v in zip(part, compute([x for _, x in part]), strict=True):
                have[k] = v
                self.db.execute("insert or replace into results values (?, ?)", (k, json.dumps(v)))
            self.db.commit()
        return [have[k] for k in keys]

    def embed(self, texts: list[str], prefix: str = "passage: ") -> list[list[float]]:
        def run(xs):
            return [[round(float(v), 5) for v in e] for e in self._embedder.encode(xs, normalize_embeddings=True)]
        return self._cached(EMBED[1], [prefix + t for t in texts], run, 64)

    def nli(self, pairs: list[tuple[str, str]]) -> list[list[float]]:
        """[entailment, neutral, contradiction] for each (headline, statement)."""
        def run(xs):
            import torch
            tok, model = self._nli
            enc = tok([a for a, _ in xs], [b for _, b in xs], return_tensors="pt", padding=True, truncation=True,
                      max_length=96)
            with torch.no_grad():
                return [[round(float(v), 4) for v in p] for p in model(**enc).logits.softmax(-1)]
        return self._cached(NLI[1], [list(p) for p in pairs], run, 16)

    def signals(self, texts: list[str], statement: str) -> list[Signals]:
        """`statement` is the claim as one plain sentence, such as "There was an explosion near the Pentagon."."""
        low = statement[0].lower() + statement[1:]
        if statement.split()[0].isupper() or any(c.isdigit() for c in statement.split()[0]):
            low = statement  # keep names such as 5G
        q = self.embed([statement.rstrip(".")], "query: ")[0]
        sims = [sum(a * b for a, b in zip(q, e, strict=True)) for e in self.embed(texts)]
        n = len(texts)
        out = self.nli([(t, h) for h in (statement, f"It is false that {low}", f"The text mentions the claim that {low}")
                        for t in texts])
        return [Signals(sims[i], out[i][0], out[i][2], out[n + i][0], out[2 * n + i][0]) for i in range(n)]
