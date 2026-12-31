"""The versioned investigation format. This model is the source; the JSON Schema and TypeScript come from it."""
import json
from datetime import date
from pathlib import Path
from typing import Annotated, Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

SCHEMA_PATH = Path(__file__).resolve().parents[2] / "case-files" / "investigation.v1.schema.json"
Url = Annotated[str, Field(pattern=r"^https?://[^/\s]")]


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Source(Model):
    name: str
    url: Url
    used_for: str


class Coverage(Model):
    sources: list[Source]
    window_start: date
    window_end: date
    known_gaps: list[str]
    matched_rows: int
    unlocated_articles: int = Field(description="Articles whose publisher country is unknown. Not on the map.")


class Country(Model):
    code: str = Field(description="ISO 3166-1 alpha-2")
    name: str
    lon: float
    lat: float


class Article(Model):
    id: str
    url: Url
    title: str | None
    publisher: str = Field(description="Publisher domain")
    lang: str | None
    seen: AwareDatetime = Field(description="When our source archived it, UTC. Not the publication time.")
    seen_precision: Literal["minute", "day"]
    publisher_date: str | None = Field(description="The date the publisher gave, unverified, as received")
    country: str | None = Field(description="Publisher's country code, or null when unknown")
    country_basis: Literal["gdelt-2018", "override", "cctld", "unknown"]
    stance: Literal["repeats", "reports-neutrally", "questions-or-debunks", "unrelated", "unclear", "unclassified"]


class FactCheck(Model):
    id: str
    url: Url
    publisher: str
    date: date | None
    rating: str | None = Field(description="The fact-checker's own words")
    claim: str


class Investigation(Model):
    schema_version: Literal["1.0"]
    id: str
    claim: str
    review_status: Literal["unreviewed", "reviewed"]
    coverage: Coverage
    countries: list[Country]
    articles: list[Article]
    fact_checks: list[FactCheck]


def schema_json() -> str:
    return json.dumps(Investigation.model_json_schema(), indent=2) + "\n"


if __name__ == "__main__":
    SCHEMA_PATH.write_text(schema_json())
