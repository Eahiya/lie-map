import type { Article } from "./investigation";

export const HOUR = 3_600_000;
const DAY = 24 * HOUR;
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

export interface CountryState {
  count: number;
  first: number;
  last: number;
}

export function countriesAt(t: Timeline, now: number, keep: (a: Article) => boolean = () => true): Map<string, CountryState> {
  const out = new Map<string, CountryState>();
  const n = countAt(t, now);
  for (let i = 0; i < n; i++) {
    const { country: code } = t.articles[i]!;
    if (!code || !keep(t.articles[i]!)) continue;
    const time = t.times[i]!;
    const s = out.get(code);
    if (s) {
      s.count++;
      s.last = time;
    } else out.set(code, { count: 1, first: time, last: time });
  }
  return out;
}

export function hourlyVolume(t: Timeline): number[] {
  const v = new Array<number>(Math.round((t.end - t.start) / HOUR)).fill(0);
  for (const time of t.times) v[Math.floor((time - t.start) / HOUR)]!++;
  return v;
}

export function nextDayStop(t: Timeline, now: number): number {
  return Math.min(t.end, (Math.floor(now / DAY) + 1) * DAY);
}
