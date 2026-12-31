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
    relevance: Literal["relevant", "unrelated", "unclear"]
    stance: Literal["repeats", "reports-neutrally", "questions-or-debunks", "unrelated", "unclear"]
    confidence: float = Field(ge=0, le=1, description="How sure the rule is. Not a probability of being right.")
    basis: str = Field(description="Why this stance was given")
    decided_by: Literal["rule", "person"]
    needs_review: bool
    copy_group: str = Field(description="ID of the earliest article with nearly the same headline")


class Link(Model):
    source_article: str | None
    source_name: str | None = Field(description="Set instead of source_article when a news agency is credited")
    target_article: str
    evidence: Literal["hyperlink", "named-credit", "near-identical-text"]
    confidence: Literal["confirmed", "possible"]
    detail: str


class Change(Model):
    kind: Literal["place", "number", "severity", "consequence"]
    detail: str


class Variant(Model):
    id: str
    wording: str = Field(description="A typical headline from the group, not its first one")
    wording_article: str
    lang: str | None
    first_seen: AwareDatetime
    articles: list[str]
    changes: list[Change] = Field(description="Differences from the earliest variant")


class Sighting(Model):
    article_id: str
    at: AwareDatetime


class PeakDay(Model):
    day: date
    articles: int


class TruthLag(Model):
    """A range, because fact-checks are dated only to the day."""
    min_hours: float
    max_hours: float
    fact_check_date: date


class Measures(Model):
    first_seen: Sighting | None
    relevant_articles: int
    publishers: int
    independent_publishers: int = Field(description="Publishers that ran at least one headline first in our sources")
    countries: int
    peak_day: PeakDay | None
    truth_lag: TruthLag | None
    variants: int


class Sentence(Model):
    text: str
    source_ids: list[str] = Field(min_length=1)


class FactCheck(Model):
    id: str
    url: Url
    publisher: str
    date: date | None
    country: str | None = Field(description="Publisher's country code, or null when unknown")
    rating: str | None = Field(description="The fact-checker's own words")
    claim: str


class Investigation(Model):
    schema_version: Literal["1.2"]
    id: str
    claim: str
    claim_lang: str
    review_status: Literal["unreviewed", "reviewed"]
    coverage: Coverage
    countries: list[Country]
    articles: list[Article]
    fact_checks: list[FactCheck]
    links: list[Link]
    variants: list[Variant]
    measures: Measures
    story: list[Sentence]


def schema_json() -> str:
    return json.dumps(Investigation.model_json_schema(), indent=2) + "\n"


if __name__ == "__main__":
    SCHEMA_PATH.write_text(schema_json())
