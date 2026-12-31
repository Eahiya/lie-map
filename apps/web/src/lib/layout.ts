import type { Article, Country, Link } from "./investigation";
import type { Timeline } from "./timeline";

type Point = [number, number];
export interface Dot {
  article: Article;
  time: number;
  position: Point;
}
export interface Arc {
  link: Link;
  time: number;
  from: Dot;
  to: Dot;
  path: Point[];
}

/** Degrees of longitude a crowded cluster may be moved. More would put it in someone else's country. */
export const MAX_SHIFT = 4;
const GOLDEN = Math.PI * (3 - Math.sqrt(5));
const STEPS = 28;
const worldSize = (zoom: number) => 512 * 2 ** zoom;

export function project(lon: number, lat: number, zoom: number): Point {
  const w = worldSize(zoom);
  const s = Math.sin((lat * Math.PI) / 180);
  return [((lon + 180) / 360) * w, (0.5 - Math.log((1 + s) / (1 - s)) / (4 * Math.PI)) * w];
}

function unproject([x, y]: Point, zoom: number): Point {
  const w = worldSize(zoom);
  return [(x / w) * 360 - 180, (Math.atan(Math.sinh(Math.PI * (1 - (2 * y) / w))) * 180) / Math.PI];
}

/** Mark radius in screen pixels. It grows more slowly than the map, so zooming in opens the clusters up. */
export const dotRadius = (zoom: number) => Math.min(8, Math.max(1.2, 2.7 * 2 ** ((zoom - 1.4) * 0.5)));

/**
 * One mark per located article. Marks fill a spiral from the publisher's country outwards in the order seen, and
 * crowded neighbours push each other slightly apart. Position inside a cluster carries no geography.
 */
export function layoutDots(t: Timeline, countries: Country[], zoom: number): Dot[] {
  const step = 1.22 * dotRadius(zoom);
  const reach = (MAX_SHIFT / 360) * worldSize(zoom);
  const totals = new Map<string, number>();
  for (const a of t.articles) if (a.country) totals.set(a.country, (totals.get(a.country) ?? 0) + 1);
  const clusters = countries.filter((c) => totals.has(c.code)).map((c) => {
    const home = project(c.lon, c.lat, zoom);
    return { code: c.code, home, at: [...home] as Point, r: step * Math.sqrt(totals.get(c.code)!) + step };
  });
  for (let round = 0; round < 120; round++) {
    for (const c of clusters) for (const k of [0, 1] as const) c.at[k] += (c.home[k] - c.at[k]) * 0.04;
    for (let i = 0; i < clusters.length; i++)
      for (let j = 0; j < i; j++) {
        const a = clusters[i]!;
        const b = clusters[j]!;
        const dx = a.at[0] - b.at[0];
        const dy = a.at[1] - b.at[1];
        const d = Math.hypot(dx, dy) || 0.01;
        const over = a.r + b.r - d;
        if (over <= 0) continue;
        // The larger cluster moves less.
        const share = b.r ** 2 / (a.r ** 2 + b.r ** 2);
        a.at[0] += (dx / d) * over * share;
        a.at[1] += (dy / d) * over * share;
        b.at[0] -= (dx / d) * over * (1 - share);
        b.at[1] -= (dy / d) * over * (1 - share);
      }
    for (const c of clusters) {
      const dx = c.at[0] - c.home[0];
      const dy = c.at[1] - c.home[1];
      const k = Math.min(1, reach / (Math.hypot(dx, dy) || 1));
      c.at[0] = c.home[0] + dx * k;
      c.at[1] = c.home[1] + dy * k;
    }
  }
  const centre = new Map(clusters.map((c) => [c.code, c.at]));
  const placed = new Map<string, number>();
  const dots: Dot[] = [];
  t.articles.forEach((article, i) => {
    const c = article.country && centre.get(article.country);
    if (!article.country || !c) return;
    const n = placed.get(article.country) ?? 0;
    placed.set(article.country, n + 1);
    const r = step * Math.sqrt(n + 0.5);
    dots.push({ article, time: t.times[i]!, position: unproject([c[0] + r * Math.cos(n * GOLDEN), c[1] + r * Math.sin(n * GOLDEN)], zoom) });
  });
  return dots;
}

/** Curves from the article that was cited to the one that cites it, only where both have a known, different country. */
export function arcsBetween(links: Link[], dots: Dot[]): Arc[] {
  const byId = new Map(dots.map((d) => [d.article.id, d]));
  const arcs: Arc[] = [];
  for (const link of links) {
    const from = link.source_article ? byId.get(link.source_article) : undefined;
    const to = byId.get(link.target_article);
    if (!from || !to || from.article.country === to.article.country) continue;
    const a = project(...from.position, 0);
    const b = project(...to.position, 0);
    const lift = 0.22 * Math.sign(b[0] - a[0] || 1);
    const mid: Point = [(a[0] + b[0]) / 2 + (b[1] - a[1]) * lift, (a[1] + b[1]) / 2 - (b[0] - a[0]) * lift];
    const path = Array.from({ length: STEPS + 1 }, (_, i): Point => {
      const k = i / STEPS;
      const [p, q, r] = [(1 - k) ** 2, 2 * k * (1 - k), k ** 2];
      return unproject([p * a[0] + q * mid[0] + r * b[0], p * a[1] + q * mid[1] + r * b[1]], 0);
    });
    path[0] = from.position;
    path[STEPS] = to.position;
    arcs.push({ link, time: Math.max(from.time, to.time), from, to, path });
  }
  return arcs;
}
