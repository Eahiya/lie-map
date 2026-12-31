"""Shared helpers for the Phase 0 source tests. Standard library only."""
import html
import re
from datetime import date
from pathlib import Path
from urllib.parse import parse_qsl, unquote, urlencode, urlsplit

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / "data" / "cache"
BUCKET = "https://storage.googleapis.com/data.gdeltproject.org/"

# A match needs EVERY pattern to hit the title or the URL. Deliberately broad: relevance is judged later.
HOAXES = {
    "5g": {
        "start": date(2020, 1, 20), "end": date(2020, 4, 14), "source": "gal",
        "ascii_token": b"5g",
        "all": [r"(?<![0-9a-z])5g(?![a-z])",
                (r"corona|covid|virus|virüs|wirus|conspir|komplo|verschw|complot|bulo|bufal|hoax|"
                 r"корон|вирус|конспир|заговор|вышк|κορων|κορον|كورونا|قرونا|کرونا|कोरोना|করোনা|கொரோனா|కరోనా|"
                 r"冠状|冠狀|肺炎|病毒|コロナ|코로나|קורונה|โควิด|โคโรนา")],
    },
    "pentagon": {
        "start": date(2023, 5, 22), "end": date(2023, 5, 25), "source": "gal",
        "all": [r"pent[aá]g|пентагон|πεντ[αά]γων|البنتاغون|پنتاگون|पेंटागन|পেন্টাগন|பென்டகன்|五角大[楼樓]|ペンタゴン|국방부|펜타곤|פנטגון",
                (r"explo|blast|patla|eksplo|robban|výbuch|vybuch|взрыв|вибух|експлоз|έκρηξ|εκρηξ|انفجار|विस्फोट|धमाक|বিস্ফোরণ|"
                 r"爆炸|爆発|폭발|פיצוץ|fake|falsa|fals[oe]|gefälscht|\bai[- ]gener|deepfake")],
    },
    "note2000": {
        "start": date(2016, 11, 8), "end": date(2016, 11, 30), "source": "gkg1",
        "all": [r"(?<!\d)2,?000(?!\d)|rupee|currency|\bnotes?\b|\brs\b|demoneti[sz]|\brbi\b",
                r"(?<!blue.)\bchips?\b|\bgps\b|\bnano\b|nanochip|microchip"],
    },
}
_COMPILED = {k: [re.compile(p, re.IGNORECASE) for p in h["all"]] for k, h in HOAXES.items()}
_BY_ID = {id(h): k for k, h in HOAXES.items()}


def clean(text: str) -> str:
    return " ".join(html.unescape(text or "").split())


def matches(hoax: dict, title: str, url: str) -> bool:
    slug = re.sub(r"[_\-/+.]", " ", unquote(url or ""))
    text = f"{title} \n {slug}"
    return all(p.search(text) for p in _COMPILED[_BY_ID[id(hoax)]])


def url_date(url: str) -> date | None:
    """Day-precision date embedded in a URL path, or None. Never guesses a missing day."""
    m = re.search(r"(?<!\d)(20[0-3]\d)([/\-_.]?)(\d{1,2})\2(\d{1,2})(?!\d)", urlsplit(url).path)
    if not m or (not m[2] and len(m[3] + m[4]) != 4):
        return None
    try:
        return date(int(m[1]), int(m[3]), int(m[4]))
    except ValueError:
        return None


def canonical_url(url: str) -> str:
    p = urlsplit(url.strip())
    host = re.sub(r"^(www|m|amp)\.", "", (p.hostname or "").lower())
    path = re.sub(r"/amp/?$", "", p.path).rstrip("/")
    q = [(k, v) for k, v in parse_qsl(p.query) if not re.match(r"utm_|fbclid|gclid|ref$|amp$|cmp", k, re.IGNORECASE)]
    return host + path + ("?" + urlencode(sorted(q)) if q else "")


def title_key(title: str) -> str:
    t = re.split(r"\s+[|–—]\s+|\s+-\s+(?=[^-]{2,40}$)", clean(title))[0]
    return re.sub(r"[\W_]+", " ", t.lower()).strip()
