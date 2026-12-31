import type { Article, FactCheck } from "./investigation";
import { DAY, HOUR, type Timeline } from "./timeline";

/** The words shown are the most-used headline of each window this long. */
export const WINDOW = 6 * HOUR;
const MIN_USES = 2;

export interface Frame {
  at: number;
  from: number;
  text: string;
  articles: Article[];
}
export interface Word {
  id: number;
  text: string;
  isNew: boolean;
}

const norm = (w: string) => w.toLowerCase().replace(/^[^\p{L}\p{N}]+|[^\p{L}\p{N}]+$/gu, "").replace(/[’']s$/, "");
const words = (s: string) => s.split(/\s+/).filter(Boolean);
/** Drop a site's name from the end of its headline: "Fake image goes viral - RTHK". */
const trimSite = (s: string) => s.replace(/\s+[-–|]\s+[^-–|]{1,30}$/, "").trim();

/**
 * The claim, then the most-used headline of each window in the claim's language. Two shared words with the claim are
 * required, which also catches headlines whose language was labelled wrongly. A frame starts when its window closes, so
 * the map never shows words before the articles that carried them.
 */
export function wordingTrack(t: Timeline, claim: string, lang: string): Frame[] {
  const track: Frame[] = [{ at: t.start, from: t.start, text: claim, articles: [] }];
  const base = new Set(words(claim).map(norm).filter((w) => w.length > 3));
  const windows = new Map<number, Map<string, Article[]>>();
  t.articles.forEach((a, i) => {
    if (a.lang !== lang || !a.title || new Set(words(a.title).map(norm).filter((w) => base.has(w))).size < 2) return;
    const start = Math.floor(t.times[i]! / WINDOW) * WINDOW;
    const groups = windows.get(start) ?? new Map<string, Article[]>();
    groups.set(a.copy_group, [...(groups.get(a.copy_group) ?? []), a]);
    windows.set(start, groups);
  });
  let current = "";
  for (const [from, groups] of [...windows].sort((a, b) => a[0] - b[0])) {
    const most = Math.max(...[...groups.values()].map((g) => g.length));
    if (most < MIN_USES) continue;
    const tied = [...groups].filter(([, g]) => g.length === most);
    const [group, articles] = tied.find(([g]) => g === current) ?? tied[0]!;
    if (group === current) continue;
    current = group;
    track.push({ at: Math.min(from + WINDOW, t.end), from, text: trimSite(articles[0]!.title!), articles });
  }
  return track;
}

export function frameAt(track: Frame[], now: number): number {
  let i = 0;
  while (i + 1 < track.length && track[i + 1]!.at <= now) i++;
  return i;
}

/** Give words that survive from one wording to the next the same ID, so they can move instead of being replaced. */
export function trackWords(texts: string[]): Word[][] {
  let next = 0;
  let prev: Word[] = [];
  return texts.map((text, n) => {
    const now = words(text);
    const a = prev.map((w) => norm(w.text));
    const b = now.map(norm);
    const len = Array.from({ length: a.length + 1 }, () => new Array<number>(b.length + 1).fill(0));
    for (let i = a.length - 1; i >= 0; i--)
      for (let j = b.length - 1; j >= 0; j--)
        len[i]![j] = a[i] && a[i] === b[j] ? len[i + 1]![j + 1]! + 1 : Math.max(len[i + 1]![j]!, len[i]![j + 1]!);
    const kept = new Map<number, number>();
    for (let i = 0, j = 0; i < a.length && j < b.length; ) {
      if (a[i] && a[i] === b[j]) kept.set(j++, prev[i++]!.id);
      else if (len[i + 1]![j]! >= len[i]![j + 1]!) i++;
      else j++;
    }
    // Words that only changed place move there; they are not new.
    const used = new Set(kept.values());
    b.forEach((w, j) => {
      if (!w || kept.has(j)) return;
      const from = prev.find((p, i) => a[i] === w && !used.has(p.id));
      if (!from) return;
      kept.set(j, from.id);
      used.add(from.id);
    });
    prev = now.map((w, j) => ({ id: kept.get(j) ?? next++, text: w, isNew: n > 0 && !kept.has(j) }));
    return prev;
  });
}

export interface Moment {
  check: FactCheck;
  /** Fact-checks give only a day, so the real time lies somewhere between these two. */
  from: number;
  by: number;
}

export function factCheckMoment(checks: FactCheck[], start: number): Moment | null {
  const first = checks.filter((c) => c.date).sort((a, b) => (a.date! < b.date! ? -1 : a.date! > b.date! ? 1 : a.id < b.id ? -1 : 1))
    .find((c) => Date.parse(c.date!) + DAY > start);
  if (!first) return null;
  const day = Date.parse(first.date!);
  return { check: first, from: Math.max(day, start), by: day + DAY };
}
