import { describe, expect, it } from "vitest";
import type { Article } from "./investigation";
import { buildTimeline, countAt, countriesAt, HOUR, hourlyVolume, MIN_FOR_ANIMATION, nextDayStop } from "./timeline";

const a = (id: string, seen: string, country: string | null = "US"): Article => ({
  id, seen, country, url: "https://x.com/" + id, title: id, publisher: "x.com", lang: "en", seen_precision: "minute",
  publisher_date: null, country_basis: "gdelt-2018", stance: "unclear",
  relevance: "relevant", confidence: 0.5, basis: "", decided_by: "rule", needs_review: false, copy_group: id,
});
const list = [
  a("3", "2023-05-23T00:10:00Z", "GB"), a("1", "2023-05-22T14:31:00Z"),
  a("2", "2023-05-22T14:59:00Z", null), a("4", "2023-05-24T09:00:00Z"),
];

describe("timeline", () => {
  const t = buildTimeline(list);

  it("sorts by time and starts on the hour before anything is visible", () => {
    expect(t.articles.map((x) => x.id)).toEqual(["1", "2", "3", "4"]);
    expect(new Date(t.start).toISOString()).toBe("2023-05-22T14:00:00.000Z");
    expect(countAt(t, t.start)).toBe(0);
  });

  it("counts an article at its exact minute, not before", () => {
    expect(countAt(t, Date.parse("2023-05-22T14:30:59Z"))).toBe(0);
    expect(countAt(t, Date.parse("2023-05-22T14:31:00Z"))).toBe(1);
    expect(countAt(t, t.end)).toBe(4);
  });

  it("never places an article with an unknown country", () => {
    const c = countriesAt(t, t.end);
    expect(c.get("US")?.count).toBe(2);
    expect(c.get("GB")?.count).toBe(1);
    expect([...c.values()].reduce((s, x) => s + x.count, 0)).toBe(3);
  });

  it("counts only the chosen articles", () => {
    expect([...countriesAt(t, t.end, (x) => x.id !== "1").entries()].map(([k, v]) => [k, v.count])).toEqual([["GB", 1], ["US", 1]]);
  });

  it("remembers when each country first and last appeared", () => {
    const us = countriesAt(t, t.end).get("US")!;
    expect(us.first).toBe(Date.parse("2023-05-22T14:31:00Z"));
    expect(us.last).toBe(Date.parse("2023-05-24T09:00:00Z"));
  });

  it("hourly volume covers the whole span and adds up", () => {
    const v = hourlyVolume(t);
    expect(v.length).toBe((t.end - t.start) / HOUR);
    expect(v[0]).toBe(2);
    expect(v.reduce((s, n) => s + n, 0)).toBe(4);
  });

  it("day steps stop at each UTC midnight, then the end", () => {
    const one = nextDayStop(t, t.start);
    expect(new Date(one).toISOString()).toBe("2023-05-23T00:00:00.000Z");
    expect(nextDayStop(t, Date.parse("2023-05-24T00:00:00Z"))).toBe(t.end);
    expect(nextDayStop(t, t.end)).toBe(t.end);
  });

  it("does not animate thin evidence", () => {
    expect(MIN_FOR_ANIMATION).toBe(5);
    expect(t.canAnimate).toBe(false);
    expect(buildTimeline([...list, a("5", "2023-05-24T10:00:00Z")]).canAnimate).toBe(true);
    expect(buildTimeline([]).canAnimate).toBe(false);
  });
});
