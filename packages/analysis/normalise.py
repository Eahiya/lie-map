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
        "tokens": ("5g",),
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
    # Phase 4 test claims. The stance rules were frozen before any of these headlines were collected.
    "lions": {
        "start": date(2020, 3, 20), "end": date(2020, 4, 5), "source": "gal",
        "tokens": ("lion", "leon", "león", "leõe", "leoa", "löwe", "loewe", "lwy", "lwó", "lvy", "lvi", "льв", "лев",
                   "aslan", "leeuw", "lejon", "singa", "λιοντ", "أسود", "اسود", "الأسد", "شیر", "शेर", "সিংহ", "狮", "獅", "ライオン", "사자"),
        "all": [(r"\blions?\b|\bleon[ei]s?\b|\bleón\b|\bleões\b|\blöwen?\b|loewen|\blwy\b|\blwów\b|\blv[iy]\b|\bльв|\bлев\b|aslan|leeuw|"
                r"lejon|\bsinga\b|λιοντ|أسود|اسود|الأسد|شیر|शेर|সিংহ|狮|獅|ライオン|사자"),
                r"russ?i|росси|росії|путин|путін|putin|rosj|mosc|moskv|moskau|москв|ρωσ|πούτιν|روس|بوتين|پوتین|रूस|पुतिन|রাশিয়া|পুতিন|俄|普京|ロシア|プーチン|러시아"],
    },
    "dolphins": {
        "start": date(2020, 3, 16), "end": date(2020, 4, 5), "source": "gal",
        "tokens": ("dolphin", "delf", "dauphin", "delphin", "golfinho", "дельфин", "дельфін", "делфин", "yunus", "lumba", "δελφ",
                   "دلافين", "دلفين", "دلفین", "डॉल्फ", "ডলফিন", "海豚", "イルカ", "돌고래"),
        "all": [r"dolphin|delf[iíy]n|dauphin|delphin|golfinho|дельф[иі]н|делфин|\byunus|lumba|δελφ[ίι]ν|دلافين|دلفين|دلفین|डॉल्फ|ডলফিন|海豚|イルカ|돌고래",
                r"veni[csz]|vene[czt]|venedig|benátk|wenecj|венец|венеці|βενετ|البندقية|ونیز|वेनिस|ভেনিস|威尼斯|ベネチア|ヴェネ|베네치아|베니스"],
    },
    "haarp": {
        "start": date(2023, 2, 6), "end": date(2023, 2, 20), "source": "gal",
        "tokens": ("haarp", "хаарп", "هارب", "χααρπ", "हार्प"),
        "all": [r"haarp|хаарп|(?<!\w)هارب(?!\w)|χααρπ|हार्प"],
    },
    "microchip": {
        "start": date(2020, 5, 5), "end": date(2020, 6, 10), "source": "gal",
        "tokens": ("chip", "чип", "чіп", "çip", "čip", "τσιπ", "شريحة", "شرائح", "رقاقة", "चिप", "চিপ", "芯片", "晶片", "チップ"),
        "all": [r"(?<!blue.)\b(?:micro)?-?chip(?:s|ped|ping|ear|ado|et|let|en)?\b|чип|чіп|\bçip|\bčip|τσιπ|شريحة|شرائح|رقاقة|चिप|চিপ|芯片|晶片|チップ",
                r"vac[cu]+in|vacin|vakcin|impf|szczep|aşı|вакцин|εμβ[όο]λ|لقاح|वैक्सीन|টিকা|疫苗|ワクチン|\bgates\b|гейтс|γκέιτς|غيتس|गेट्स|盖茨|蓋茲"],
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
