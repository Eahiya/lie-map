import type { Article } from "./investigation";
import type { Stance } from "./stance";

export const HOUR = 3_600_000;
export const DAY = 24 * HOUR;
/** Brief, section 9: fewer sources than this is not enough evidence to play a spread. */
export const MIN_FOR_ANIMATION = 5;

export interface Timeline {
  articles: Article[];
  times: number[];
  start: number;
  end: number;
  canAnimate: boolean;
}

export function buildTimeline(input: Article[]): Timeline {
  const articles = [...input].sort((a, b) => Date.parse(a.seen) - Date.parse(b.seen));
  const times = articles.map((a) => Date.parse(a.seen));
  const first = times[0] ?? 0;
  const last = times.at(-1) ?? 0;
  const start = Math.floor(first / HOUR) * HOUR - (first % HOUR === 0 ? HOUR : 0);
  return { articles, times, start, end: (Math.floor(last / HOUR) + 1) * HOUR, canAnimate: articles.length >= MIN_FOR_ANIMATION };
}

/** Number of articles seen at or before `now`. */
export function countAt(t: Timeline, now: number): number {
  let lo = 0;
  let hi = t.times.length;
  while (lo < hi) {
    const mid = (lo + hi) >> 1;
    if (t.times[mid]! <= now) lo = mid + 1;
    else hi = mid;
  }
  return lo;
}

/** Articles per hour, split by stance. */
export function hourlyVolume(t: Timeline): Record<Stance, number>[] {
  const v = Array.from({ length: Math.round((t.end - t.start) / HOUR) }, () => (
    { repeats: 0, "reports-neutrally": 0, "questions-or-debunks": 0, unclear: 0, unrelated: 0 }
  ));
  t.articles.forEach((a, i) => v[Math.floor((t.times[i]! - t.start) / HOUR)]![a.stance]++);
  return v;
}

export function nextDayStop(t: Timeline, now: number): number {
  return Math.min(t.end, (Math.floor(now / DAY) + 1) * DAY);
}
