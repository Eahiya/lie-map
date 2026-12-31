import type { Article } from "./investigation";

/** A made-up article, for tests only. */
export const make = (over: Partial<Article>): Article => ({
  id: "x", url: "https://example.org/", title: "Pentagon explosion photo", publisher: "example.org", lang: "en",
  seen: "2023-05-22T14:31:00Z", seen_precision: "minute", publisher_date: null, country: "US", country_basis: "override",
  relevance: "relevant", stance: "unclear", confidence: 0.5, basis: "", decided_by: "rule", needs_review: false,
  copy_group: over.id ?? "x", ...over,
});
