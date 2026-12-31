"""Stream GDELT archive files, keep only matching rows, cache one JSONL per day. Resumable.

usage: python -m packages.sources.gdelt HOAX [START END]
GAL files appear in short bursts after :00, :15, :30 and :45, so only those minutes are requested.
"""
import csv
import gzip
import io
import json
import sys
import time
import urllib.error
import urllib.request
import zipfile
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from datetime import date, timedelta

from packages.analysis.normalise import BUCKET, CACHE, HOAXES, clean, matches

MINUTES = [q + m for q in (0, 15, 30, 45) for m in range(8)]
csv.field_size_limit(10**9)


def fetch(path: str) -> bytes | None:
    """Bytes, or None when the file does not exist. Raises after 4 failed attempts."""
    for attempt in range(4):
        try:
            with urllib.request.urlopen(BUCKET + path, timeout=30) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            err = e
        except OSError as e:
            err = e
        time.sleep(0.5 * 2**attempt)
    raise RuntimeError(f"{path}: {err}")


def gal_row(a, title, stamp):
    """`seen` is the archive file's time. GAL's own `date` can be the publisher's, which may be wrong."""
    seen = f"{stamp[:4]}-{stamp[4:6]}-{stamp[6:8]}T{stamp[8:10]}:{stamp[10:12]}:00Z"
    return {"url": a["url"], "title": title, "domain": a.get("domain"), "lang": a.get("lang"),
            "seen": seen, "seen_precision": "minute", "publisher_date": a.get("date"), "via": "gdelt-gal"}


def _any(tokens: list[bytes], line: bytes) -> bool:
    low = line.decode("utf8", "replace").lower().encode()
    return any(t in low for t in tokens)


def gal_file(args):
    hoax, stamp = args
    body = fetch(f"gdeltv3/gal/{stamp}00.gal.json.gz")
    if not body:
        return 0, 0, 0, []
    rows, n = [], 0
    raw = gzip.decompress(body)
    tokens = [x.encode() for x in HOAXES[hoax].get("tokens", ())]  # skip JSON parsing for rows that cannot match
    for bline in raw.split(b"\n"):
        if not bline.strip():
            continue
        n += 1
        if tokens and not _any(tokens, bline):
            continue
        line = bline.decode("utf8", "replace")
        try:
            a = json.loads(line)
        except ValueError:
            continue
        title = clean(a.get("title"))
        if matches(HOAXES[hoax], title, a.get("url", "")):
            rows.append(gal_row(a, title, stamp))
    return 1, len(body), n, rows


def gkg1_day(hoax, day):
    body = fetch(f"gkg/{day:%Y%m%d}.gkg.csv.zip")
    if not body:
        return 0, 0, 0, []
    z = zipfile.ZipFile(io.BytesIO(body))
    rows, n = [], 0
    with z.open(z.namelist()[0]) as f:
        for line in io.TextIOWrapper(f, "utf8", "replace"):
            for url in line.rstrip("\n").split("\t")[-1].split("<UDIV>"):
                n += 1
                if matches(HOAXES[hoax], "", url):
                    rows.append({"url": url, "title": None, "domain": url.split("/")[2] if "//" in url else None,
                                 "lang": None, "seen": day.isoformat(), "seen_precision": "day", "via": "gdelt-gkg1"})
    return 1, len(body), n, rows


def one_day(args):
    hoax, day = args
    out = CACHE / hoax / f"{day}.jsonl"
    meta = out.with_suffix(".meta.json")
    if meta.exists():
        return json.loads(meta.read_text())
    if HOAXES[hoax]["source"] == "gkg1":
        parts = [gkg1_day(hoax, day)]
    else:
        stamps = [(hoax, f"{day:%Y%m%d}{h:02}{m:02}") for h in range(24) for m in MINUTES]
        with ThreadPoolExecutor(32) as ex:
            parts = list(ex.map(gal_file, stamps))
    rows = [r for p in parts for r in p[3]]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    m = {"day": str(day), "files": sum(p[0] for p in parts), "bytes": sum(p[1] for p in parts),
         "scanned": sum(p[2] for p in parts), "matched": len(rows)}
    meta.write_text(json.dumps(m))
    return m


def main():
    hoax = sys.argv[1]
    start, end = (map(date.fromisoformat, sys.argv[2:4]) if len(sys.argv) > 3
                  else (HOAXES[hoax]["start"], HOAXES[hoax]["end"]))
    days = [(hoax, start + timedelta(d)) for d in range((end - start).days + 1)]
    t = time.time()
    with ProcessPoolExecutor(4) as ex:
        ms = list(ex.map(one_day, days))
    print(hoax, start, end, "days", len(ms), "empty days", [m["day"] for m in ms if not m["files"]],
          f"GB {sum(m['bytes'] for m in ms) / 1e9:.2f} scanned {sum(m['scanned'] for m in ms):,}",
          "matched", sum(m["matched"] for m in ms), f"{time.time() - t:.0f}s")


if __name__ == "__main__":
    main()
