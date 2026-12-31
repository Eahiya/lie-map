import { describe, expect, it } from "vitest";
import { arcsBetween, dotRadius, layoutDots, MAX_SHIFT, project } from "./layout";
import { make } from "./testing";
import { buildTimeline } from "./timeline";

const countries = [
  { code: "DE", name: "Germany", lon: 10, lat: 51 }, { code: "AT", name: "Austria", lon: 14, lat: 47.5 },
  { code: "US", name: "United States", lon: -97, lat: 39 },
];
const many = [
  ...Array.from({ length: 60 }, (_, i) => make({ id: `d${i}`, country: "DE", seen: new Date(i * 60_000).toISOString() })),
  ...Array.from({ length: 30 }, (_, i) => make({ id: `a${i}`, country: "AT", seen: new Date(i * 60_000).toISOString() })),
  make({ id: "u", country: "US", seen: new Date(0).toISOString() }), make({ id: "none", country: null }),
];
const t = buildTimeline(many);

describe("layoutDots", () => {
  const dots = layoutDots(t, countries, 1.4);
  const px = (id: string) => project(...dots.find((d) => d.article.id === id)!.position, 1.4);
  const gap = (a: [number, number], b: [number, number]) => Math.hypot(a[0] - b[0], a[1] - b[1]);

  it("draws one mark per located article, in the order seen", () => {
    expect(dots).toHaveLength(91);
    expect(dots.map((d) => d.time)).toEqual([...dots.map((d) => d.time)].sort((a, b) => a - b));
  });
  it("does not stack marks from the same country", () => {
    const de = dots.filter((d) => d.article.country === "DE").map((d) => project(...d.position, 1.4));
    let min = Infinity;
    de.forEach((a, i) => de.slice(0, i).forEach((b) => (min = Math.min(min, gap(a, b)))));
    expect(min).toBeGreaterThan(1.7 * dotRadius(1.4));
  });
  it("puts the first article nearest the middle of its cluster", () => {
    expect(gap(px("d0"), px("d1"))).toBeLessThan(gap(px("d0"), px("d59")));
  });
  it("never moves a cluster far from its country, even when a small map is crowded", () => {
    const crowd = [...countries, { code: "GR", name: "Greece", lon: 22, lat: 39.5 }, { code: "IT", name: "Italy", lon: 12, lat: 43 }];
    const busy = buildTimeline(crowd.flatMap((c) => Array.from({ length: 90 }, (_, i) => make({ id: `${c.code}${i}`, country: c.code }))));
    for (const zoom of [-0.1, 0.5, 1.4]) {
      const all = layoutDots(busy, crowd, zoom);
      for (const c of crowd) {
        const mine = all.filter((d) => d.article.country === c.code).map((d) => project(...d.position, 0));
        const mid = [0, 1].map((k) => mine.reduce((n, p) => n + p[k]!, 0) / mine.length) as [number, number];
        expect((gap(mid, project(c.lon, c.lat, 0)) * 360) / 512).toBeLessThan(MAX_SHIFT + 0.5);
      }
    }
  });
  it("separates crowded neighbours but leaves isolated countries in place", () => {
    const real = gap(project(10, 51, 1.4), project(14, 47.5, 1.4));
    expect(gap(px("d0"), px("a0"))).toBeGreaterThan(real);
    expect(gap(px("u"), project(-97, 39, 1.4))).toBeLessThan(3);
  });
});

describe("arcsBetween", () => {
  const dots = layoutDots(t, countries, 1.4);
  const link = { source_article: "d0", source_name: null, target_article: "a5", evidence: "hyperlink", confidence: "confirmed", detail: "" } as const;
  it("draws only between located articles in different countries", () => {
    const arcs = arcsBetween([link, { ...link, target_article: "d3" }, { ...link, target_article: "none" },
      { ...link, source_article: null, source_name: "Reuters" }], dots);
    expect(arcs.map((a) => a.link.target_article)).toEqual(["a5"]);
    expect(arcs[0]!.path[0]).toEqual(dots.find((d) => d.article.id === "d0")!.position);
    expect(arcs[0]!.time).toBe(5 * 60_000);
  });
});
