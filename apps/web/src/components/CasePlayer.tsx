"use client";

import dynamic from "next/dynamic";
import { useCallback, useEffect, useMemo, useState, useSyncExternalStore } from "react";
import type { Investigation } from "@/lib/investigation";
import { PAPER, SHOWN, type Stance, STANCES } from "@/lib/stance";
import { buildTimeline, countAt, countriesAt, HOUR, hourlyVolume, nextDayStop } from "@/lib/timeline";
import { Findings } from "./Findings";

const SpreadMap = dynamic(() => import("./SpreadMap"), {
  ssr: false,
  loading: () => <p className="grid h-full place-items-center">Loading the map…</p>,
});

/** Timeline hours shown per real second at 1x. */
const RATE = 3;
const PAGE = 25;
const button = "cursor-pointer rounded border border-line px-3 py-2 transition-colors duration-150 hover:bg-ink-2 disabled:cursor-default disabled:opacity-60";
const when = new Intl.DateTimeFormat("en-GB", {
  day: "2-digit", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit", timeZone: "UTC",
});
const stamp = (ms: number) => `${when.format(ms)} UTC`;

const QUERY = "(prefers-reduced-motion: reduce)";
function useReducedMotion() {
  return useSyncExternalStore(
    (cb) => {
      const m = matchMedia(QUERY);
      m.addEventListener("change", cb);
      return () => m.removeEventListener("change", cb);
    },
    () => matchMedia(QUERY).matches,
    () => false,
  );
}

export function CasePlayer({ data }: { data: Investigation }) {
  const t = useMemo(() => buildTimeline(data.articles.filter((a) => a.relevance !== "unrelated")), [data]);
  const volume = useMemo(() => hourlyVolume(t), [t]);
  const reduced = useReducedMotion();
  const [now, setNow] = useState(t.canAnimate ? t.start : t.end);
  const [running, setRunning] = useState(false);
  const [speed, setSpeed] = useState(1);
  const [selected, setSelected] = useState<string | null>(null);
  const [stance, setStance] = useState<Stance | null>(null);
  const [limit, setLimit] = useState(PAGE);
  const playing = running && !reduced && now < t.end;

  useEffect(() => {
    if (!playing) return;
    let frame = 0;
    let last = performance.now();
    const tick = (ts: number) => {
      const step = Math.min(Math.max(ts - last, 0), 100) * RATE * speed * (HOUR / 1000);
      last = ts;
      setNow((n) => Math.min(n + step, t.end));
      frame = requestAnimationFrame(tick);
    };
    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, [playing, speed, t.end]);

  const seen = t.articles.slice(0, countAt(t, now));
  const inStance = seen.filter((a) => !stance || a.stance === stance);
  const count = inStance.length;
  const states = useMemo(() => countriesAt(t, now, (a) => !stance || a.stance === stance), [t, now, stance]);
  const unrelated = data.articles.length - t.articles.length;
  const toReview = data.articles.filter((a) => a.needs_review).length;
  const names = useMemo(() => new Map(data.countries.map((c) => [c.code, c.name])), [data]);
  const onSelect = useCallback((code: string | null) => {
    setSelected(code);
    setLimit(PAGE);
  }, []);

  const visible = inStance.filter((a) => !selected || a.country === selected).reverse();
  const ranked = [...states].sort((a, b) => b[1].count - a[1].count);
  const unlocated = inStance.filter((a) => !a.country).length;
  const peak = Math.max(1, ...volume);

  const toggle = () => {
    if (playing) return setRunning(false);
    if (now >= t.end) setNow(t.start);
    setRunning(true);
  };

  return (
    <main className="mx-auto max-w-[1500px] p-4 lg:p-6">
      <header className="mb-4 flex flex-col gap-1">
        <p className="text-sm text-muted">The Lie Map · Demo case, not yet reviewed</p>
        <h1 className="font-serif text-3xl leading-tight text-balance lg:text-4xl">“{data.claim}”</h1>
        <p className="text-sm text-muted">
          The Lie Map does not decide what is true. See the{" "}
          <a className="underline" href="#fact-checks">published fact-checks</a>.
        </p>
      </header>

      <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_380px]">
        <div>
          <div className="h-[46dvh] min-h-[280px] overflow-hidden rounded border border-line text-ink lg:h-[62dvh] [&>p]:text-paper">
            <SpreadMap
              countries={data.countries} states={states} now={now} selected={selected}
              showPulse={!reduced && t.canAnimate} onSelect={onSelect}
              color={stance ? STANCES[stance].rgb : PAPER}
            />
          </div>
          <p className="mt-2 text-sm text-muted">
            Each circle is the <strong className="text-paper">publisher’s country</strong>, not where readers were. Larger
            circles mean more articles.
          </p>
          <fieldset className="mt-4">
            <legend className="text-sm text-muted">Show articles that</legend>
            <div className="mt-1 flex flex-wrap gap-2">
              {[null, ...SHOWN].map((s) => {
                const n = s ? seen.filter((a) => a.stance === s).length : seen.length;
                return (
                  <label
                    key={s ?? "all"}
                    className="cursor-pointer rounded border border-line px-3 py-2 text-sm transition-colors duration-150 hover:bg-ink-2 has-checked:border-paper has-checked:bg-ink-2 has-focus-visible:outline-2 has-focus-visible:outline-paper"
                  >
                    <input
                      type="radio" name="stance" className="sr-only" checked={stance === s}
                      onChange={() => {
                        setStance(s);
                        setLimit(PAGE);
                      }}
                    />
                    {s && <span aria-hidden="true" className={STANCES[s].text}>{STANCES[s].symbol} </span>}
                    {s ? STANCES[s].label : "All"} <span className="font-mono tabular-nums">{n}</span>
                  </label>
                );
              })}
            </div>
            <p className="mt-2 text-sm text-muted">
              Labels come from rules that read only the headline.
              {toReview > 0 && ` ${toReview} headlines are waiting for a person to decide, because the rules never label an article as repeating the claim.`}
            </p>
          </fieldset>

          {t.canAnimate ? (
            <section aria-label="Timeline" className="mt-4">
              <div className="flex flex-wrap items-center gap-3">
                {reduced ? (
                  <>
                    <button className={button} onClick={() => setNow(t.start)}>Start</button>
                    <button className={button} disabled={now >= t.end} onClick={() => setNow(nextDayStop(t, now))}>
                      Next day
                    </button>
                  </>
                ) : (
                  <>
                    <button className={`${button} w-20 bg-paper font-semibold text-ink hover:bg-white`} onClick={toggle}>
                      {playing ? "Pause" : now >= t.end ? "Replay" : "Play"}
                    </button>
                    <label className="flex items-center gap-2 text-sm">
                      Speed
                      <select
                        className="rounded border border-line bg-ink px-2 py-2" value={speed}
                        onChange={(e) => setSpeed(Number(e.target.value))}
                      >
                        {[0.5, 1, 2, 4].map((s) => <option key={s} value={s}>{s}×</option>)}
                      </select>
                    </label>
                  </>
                )}
                <output className="font-mono text-sm tabular-nums" data-testid="clock">{stamp(now)}</output>
              </div>
              <svg
                className="mt-3 block h-14 w-full" viewBox={`0 0 ${volume.length} 1`} preserveAspectRatio="none"
                role="img" aria-label={`Articles seen per hour. The busiest hour had ${peak}.`}
              >
                {volume.map((v, i) => (
                  <rect
                    key={i} x={i + 0.1} width={0.8} y={1 - v / peak} height={v / peak}
                    className={t.start + i * HOUR <= now ? "fill-paper" : "fill-line"}
                  />
                ))}
              </svg>
              <input
                type="range" className="block w-full accent-paper" aria-label="Time" aria-valuetext={stamp(now)}
                min={t.start} max={t.end} step={60_000} value={now}
                onChange={(e) => {
                  setRunning(false);
                  setNow(Number(e.target.value));
                }}
              />
              <p className="mt-1 text-sm text-muted">Articles seen per hour. Busiest hour: {peak}.</p>
            </section>
          ) : (
            <p role="status" className="mt-4 rounded border border-line p-4">
              Not enough evidence. Only {t.articles.length} {t.articles.length === 1 ? "source was" : "sources were"} found,
              so no spread is played.
            </p>
          )}
        </div>

        <aside className="min-w-0">
          <dl className="grid grid-cols-2 gap-4 border-b border-line pb-4">
            <div>
              <dt className="text-sm text-muted">Articles so far</dt>
              <dd className="font-mono text-3xl tabular-nums" data-testid="count">{count}</dd>
            </div>
            <div>
              <dt className="text-sm text-muted">Countries so far</dt>
              <dd className="font-mono text-3xl tabular-nums">{states.size}</dd>
            </div>
          </dl>

          <label className="mt-4 block text-sm">
            Publisher country
            <select
              className="mt-1 block w-full rounded border border-line bg-ink px-2 py-2" value={selected ?? ""}
              onChange={(e) => onSelect(e.target.value || null)}
            >
              <option value="">All countries</option>
              {selected && !states.has(selected) && <option value={selected}>{names.get(selected)} (0)</option>}
              {ranked.map(([code, s]) => <option key={code} value={code}>{names.get(code)} ({s.count})</option>)}
            </select>
          </label>
          {unlocated > 0 && (
            <p className="mt-2 text-sm text-muted">{unlocated} with an unknown publisher country are not on the map.</p>
          )}

          <h2 className="mt-4 font-serif text-xl">Latest sources</h2>
          <div
            className="mt-2 max-h-[46dvh] overflow-y-auto pr-2" tabIndex={0} role="region" aria-label="Latest sources"
          >
            {visible.length === 0 && (
              <p className="text-muted">{selected ? "Nothing from this country yet." : "Nothing seen yet. Press play."}</p>
            )}
            <ol className="divide-y divide-line">
              {visible.slice(0, limit).map((a) => (
                <li key={a.id} className="py-3">
                  <a
                    className="font-serif text-lg leading-snug wrap-anywhere hover:underline" href={a.url} dir="auto"
                    lang={a.lang ?? undefined} target="_blank" rel="noopener noreferrer nofollow"
                  >
                    {a.title ?? a.url}
                  </a>
                  <p className="mt-1 text-sm">
                    <span aria-hidden="true" className={STANCES[a.stance].text}>{STANCES[a.stance].symbol} </span>
                    {STANCES[a.stance].label}
                    <span className="text-muted"> · {a.decided_by === "person" ? "decided by a person" : a.basis}</span>
                  </p>
                  <p className="mt-1 text-sm text-muted wrap-anywhere">
                    {a.publisher} · {a.country ? names.get(a.country) : "Country unknown"}
                    <br />
                    <span className="font-mono text-xs tabular-nums">Seen {stamp(Date.parse(a.seen))}</span>
                  </p>
                </li>
              ))}
            </ol>
            {visible.length > limit && (
              <button className={`${button} my-3 w-full`} onClick={() => setLimit((l) => l + 100)}>
                Show more ({visible.length - limit} left)
              </button>
            )}
          </div>
        </aside>
      </div>

      <Findings data={data} />

      <div className="mt-10 grid gap-10 border-t border-line pt-6 lg:grid-cols-2">
        <section id="fact-checks">
          <h2 className="font-serif text-2xl">Published fact-checks</h2>
          {data.fact_checks.length === 0 ? (
            <p className="mt-2">No published fact-check found. That does not mean the claim is true or false.</p>
          ) : (
            <ul className="mt-2 divide-y divide-line">
              {data.fact_checks.map((f) => (
                <li key={f.id} className="py-3">
                  <a className="underline" href={f.url} target="_blank" rel="noopener noreferrer nofollow">{f.publisher}</a>
                  <span className="ml-2 font-mono text-sm tabular-nums text-muted">{f.date ?? "Date unknown"}</span>
                  <p className="mt-1" dir="auto"><span className="text-muted">Rating, in their words:</span> {f.rating ?? "none given"}</p>
                </li>
              ))}
            </ul>
          )}
        </section>
        <section>
          <h2 className="font-serif text-2xl">What this covers</h2>
          <p className="mt-2">
            {data.articles.length} articles seen from {data.coverage.window_start} to {data.coverage.window_end}.{" "}
            {unrelated} were judged unrelated and left out. First seen in our sources:{" "}
            {data.measures.first_seen ? stamp(Date.parse(data.measures.first_seen.at)) : "nothing found"}. This is not the
            claim’s origin.
          </p>
          <ul className="mt-3 list-disc space-y-1 pl-5 text-muted">
            {data.coverage.known_gaps.map((g) => <li key={g}>{g}</li>)}
          </ul>
          <p className="mt-3 text-sm">
            Sources:{" "}
            {data.coverage.sources.map((s, i) => (
              <span key={s.name}>
                {i > 0 && ", "}
                <a className="underline" href={s.url} target="_blank" rel="noopener noreferrer">{s.name}</a> ({s.used_for})
              </span>
            ))}
          </p>
        </section>
      </div>
    </main>
  );
}
