"""Find our matched articles in GDELT's 15-minute GKG files and keep their outgoing links.

usage: python -m packages.sources.gkg_links HOAX
Keeps only: links that point to another matched article, news-agency credits, and the page's own publication time.
Author fields can hold ordinary people's names, so anything that is not a known agency is dropped here and never stored.
"""
import html
import io
import json
import re
import sys
import time
import zipfile
from concurrent.futures import ProcessPoolExecutor
from datetime import UTC, datetime, timedelta

from packages.analysis.normalise import CACHE, canonical_url
from packages.sources.gdelt import fetch

AGENCIES = {
    "Associated Press": r"associated press|\bap\b", "Reuters": r"reuters", "AFP": r"agence france[- ]presse|\bafp\b",
    "dpa": r"\bdpa\b", "EFE": r"\befe\b", "ANSA": r"\bansa\b", "Bloomberg": r"bloomberg", "PTI": r"press trust of india|\bpti\b",
    "ANI": r"\bani\b", "IANS": r"\bians\b", "TASS": r"\btass\b|\bтасс\b", "Xinhua": r"xinhua|新华社|新華社",
    "Yonhap": r"yonhap", "Kyodo": r"kyodo", "CNN Newsource": r"cnn newsource|cnn wire", "Europa Press": r"europa press",
}
_AGENCY = {k: re.compile(p, re.IGNORECASE) for k, p in AGENCIES.items()}


def agencies_in(text: str) -> list[str]:
    return [name for name, p in _AGENCY.items() if p.search(text or "")]


def tag(extras: str, name: str) -> str:
    m = re.search(f"<{name}>(.*?)</{name}>", extras, re.DOTALL)
    return html.unescape(m[1]) if m else ""


def parse_row(line: bytes, ours: dict[str, str]) -> dict | None:
    """`ours` maps canonical URL -> canonical URL of matched articles."""
    head = line.split(b"\t", 5)
    if len(head) < 6:
        return None
    me = canonical_url(head[4].decode("utf8", "replace"))
    if me not in ours:
        return None
    extras = line.rsplit(b"\t", 1)[-1].decode("utf8", "replace")
    links = {canonical_url(u) for u in tag(extras, "PAGE_LINKS").split(";") if u.startswith("http")}
    stamp = tag(extras, "PAGE_PRECISEPUBTIMESTAMP")
    return {"article": me, "links": sorted((links & ours.keys()) - {me}), "n_links": len(links),
            "credits": agencies_in(tag(extras, "PAGE_AUTHORS")), "published": stamp or None}


_ours: dict[str, str] = {}


def init(ours):
    _ours.update(ours)


def one_file(path):
    body = fetch(path)
    if not body:
        return 0, []
    try:
        z = zipfile.ZipFile(io.BytesIO(body))
        rows = [r for line in z.read(z.namelist()[0]).split(b"\n") if (r := parse_row(line, _ours))]
    except zipfile.BadZipFile:
        return 0, []
    return len(body), rows


def main():
    hoax = sys.argv[1]
    seen = [json.loads(x) for p in sorted((CACHE / hoax).glob("*.jsonl")) for x in p.read_text().split("\n") if x]
    ours = {k: k for r in seen if (k := canonical_url(r["url"]))}
    times = [datetime.fromisoformat(r["seen"]) for r in seen]
    if times[0].tzinfo is None:
        sys.exit("needs minute precision")
    t = min(times).replace(minute=0, second=0).astimezone(UTC)
    paths = []
    while t <= max(times) + timedelta(hours=1):
        paths += [f"gdeltv2/{t:%Y%m%d%H%M%S}{kind}.gkg.csv.zip" for kind in ("", ".translation")]
        t += timedelta(minutes=15)
    t0, found, size, missing = time.time(), {}, 0, 0
    with ProcessPoolExecutor(8, initializer=init, initargs=(ours,)) as ex:
        for n, rows in ex.map(one_file, paths, chunksize=2):
            size += n
            missing += n == 0
            for r in rows:
                found.setdefault(r["article"], r)
    out = CACHE / f"{hoax}-gkg.jsonl"
    out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in found.values()))
    print(f"{hoax}: {len(paths)} files ({missing} missing), {size / 1e9:.1f} GB, found {len(found)}/{len(ours)} articles, "
          f"with links {sum(r['n_links'] > 0 for r in found.values())}, "
          f"internal links {sum(len(r['links']) for r in found.values())}, "
          f"credits {sum(bool(r['credits']) for r in found.values())}, {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
