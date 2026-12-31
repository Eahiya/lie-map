"""Download the reference files needed to build a case. Skips files already present (about 300 MB in total)."""
import shutil
import urllib.request

from packages.analysis.normalise import CACHE

GCS = "https://storage.googleapis.com/"
FILES = {
    "domains-by-country-2018.txt": GCS + "data.gdeltproject.org/blog/2018-news-outlets-by-country-may2018-update/"
                                         "MASTER-GDELTDOMAINSBYCOUNTRY-MAY2018.TXT",
    "claimreview-feed.json": GCS + "datacommons-feeds/factcheck/latest/data.json",
    "ne_countries.geojson": "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/"
                            "ne_50m_admin_0_countries.geojson",
}

if __name__ == "__main__":
    CACHE.mkdir(parents=True, exist_ok=True)
    for name, url in FILES.items():
        out = CACHE / name
        if out.exists():
            print("have", name)
            continue
        part = out.with_suffix(".part")
        with urllib.request.urlopen(url, timeout=60) as r, part.open("wb") as f:
            shutil.copyfileobj(r, f)
        part.replace(out)
        print("downloaded", name)
