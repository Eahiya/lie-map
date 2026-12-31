"""Publisher domain -> country. Unknown stays unknown: a wrong point on the map is worse than none."""
import csv
import json
from dataclasses import dataclass

from packages.analysis.normalise import CACHE, ROOT

RENAMED = {"Macedonia": "MK", "Reunion": "RE", "Slovak Republic": "SK"}
# Country-code domains widely sold to anyone, so they say nothing about location.
GENERIC_CC = {"ai", "am", "cc", "co", "fm", "gg", "io", "la", "ly", "me", "sh", "to", "tv", "ws"}


@dataclass
class Countries:
    table: dict[str, str]
    places: dict[str, tuple[str, float, float]]
    overrides: dict[str, str | None]

    def __post_init__(self):
        self.by_name = {name: code for code, (name, _, _) in self.places.items()} | RENAMED

    def resolve(self, domain: str | None) -> tuple[str | None, str]:
        parts = (domain or "").lower().split(".")
        parents = [".".join(parts[i:]) for i in range(len(parts) - 1)]
        for d in parents:
            if d in self.overrides:
                code = self.overrides[d]
                return (code, "override") if code else (None, "unknown")
        for d in parents:
            code = self.by_name.get(self.table.get(d))
            if code in self.places:
                return code, "gdelt-2018"
        tld = parts[-1]
        code = "GB" if tld == "uk" else tld.upper()
        if tld not in GENERIC_CC and code in self.places:
            return code, "cctld"
        return None, "unknown"


def places_from(features: list[dict]):
    """Natural Earth gives some territories their country's code, so the most populous feature wins."""
    places, names = {}, {}
    for f in sorted(features, key=lambda f: f["properties"]["POP_EST"]):
        p = f["properties"]
        code = p["ISO_A2_EH"]
        if len(code) == 2 and code.isalpha():
            places[code] = (p["NAME_LONG"], round(p["LABEL_X"], 2), round(p["LABEL_Y"], 2))
            names |= {p[k]: code for k in ("NAME", "NAME_LONG", "ADMIN")}
    return places, names


def load() -> Countries:
    table = {}
    for line in (CACHE / "domains-by-country-2018.txt").read_text(errors="replace").splitlines():
        c = line.split("\t")
        if len(c) >= 3:
            table[c[0].lower()] = c[2].strip()
    places, names = places_from(json.loads((CACHE / "ne_countries.geojson").read_text())["features"])
    with (ROOT / "packages" / "analysis" / "publisher-countries.csv").open() as f:
        overrides = {r["domain"]: r["country"] or None for r in csv.DictReader(f)}
    c = Countries(table, places, overrides)
    c.by_name |= names
    return c
