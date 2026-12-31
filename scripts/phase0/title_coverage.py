"""When do GDELT files start carrying headlines? Samples one 15-minute GKG file per date, plus GAL's start."""
import io
import sys
import zipfile
from concurrent.futures import ThreadPoolExecutor

from scripts.phase0.collect import fetch

GKG = [f"{y}{md}" for y in (2017, 2018, 2019) for md in ("0301", "0601", "0901", "1201")]
GAL = ["20190901", "20191101", "20191201", "20200101", "20210601", "20220601", "20240601", "20251201", "20261220"]


def gkg(day):
    b = fetch(f"gdeltv2/{day}120000.gkg.csv.zip")
    if not b:
        return f"gkg {day} missing"
    z = zipfile.ZipFile(io.BytesIO(b))
    rows = z.read(z.namelist()[0]).split(b"\n")[:-1]
    return f"gkg {day} rows {len(rows)} titles {sum(b'<PAGE_TITLE>' in r for r in rows)}"


def gal(day):
    hits = [m for m in range(20) if fetch(f"gdeltv3/gal/{day}12{m:02}00.gal.json.gz")]
    return f"gal {day} files in 12:00-12:19: {len(hits)}"


if __name__ == "__main__":
    with ThreadPoolExecutor(8) as ex:
        sys.stdout.write("\n".join([*ex.map(gkg, GKG), *ex.map(gal, GAL)]) + "\n")
