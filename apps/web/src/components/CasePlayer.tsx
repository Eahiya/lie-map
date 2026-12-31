"use client";

import { AnimatePresence, motion } from "motion/react";
import dynamic from "next/dynamic";
import Link from "next/link";
import { useCallback, useEffect, useMemo, useRef, useState, useSyncExternalStore } from "react";
import type { Investigation } from "@/lib/investigation";
import { SHOWN, type Stance, STANCES } from "@/lib/stance";
import { buildTimeline, countAt, HOUR, hourlyVolume, nextDayStop } from "@/lib/timeline";
import { factCheckMoment, frameAt, trackWords, WINDOW, wordingTrack } from "@/lib/wording";
import { ClaimWords } from "./ClaimWords";
import { Findings } from "./Findings";
import { Scrubber } from "./Scrubber";
import { SourcesPanel } from "./SourcesPanel";
import type { Insets } from "./SpreadMap";

const SpreadMap = dynamic(() => import("./SpreadMap"), { ssr: false });

/** Timeline hours shown per real second at 1x. */
const RATE = 2;
/** Width of the open sources panel on wide screens. */
const PANEL = 400;
const when = new Intl.DateTimeFormat("en-GB", {
  day: "2-digit", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit", timeZone: "UTC",
});
const day = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" });
const short = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit", timeZone: "UTC" });
const hour = new Intl.DateTimeFormat("en-GB", { hour: "2-digit", minute: "2-digit", timeZone: "UTC" });
const stamp = (ms: number) => `${when.format(ms)} UTC`;
const stampIso = (iso: string) => stamp(Date.parse(iso));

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
  const track = useMemo(() => wordingTrack(t, data.claim, data.claim_lang), [t, data]);
  const words = useMemo(() => trackWords(track.map((f) => f.text)), [track]);
  const moment = useMemo(() => factCheckMoment(data.fact_checks, t.start), [data, t]);
  const reduced = useReducedMotion();
  const [now, setNow] = useState(t.canAnimate ? t.start : t.end);
  const [running, setRunning] = useState(false);
  const [speed, setSpeed] = useState(1);
  const [stance, setStance] = useState<Stance | null>(null);
  const [confirmed, setConfirmed] = useState(true);
  const [possible, setPossible] = useState(false);
  const [open, setOpen] = useState(false);
  const [article, setArticle] = useState<string | null>(null);
  const [country, setCountry] = useState<string | null>(null);
  const [said, setSaid] = useState("");
  const playing = running && !reduced && now < t.end;

  const top = useRef<HTMLDivElement>(null);
  const bottom = useRef<HTMLDivElement>(null);
  const sources = useRef<HTMLButtonElement>(null);
  const [insets, setInsets] = useState<Insets>({ top: 40, right: 24, bottom: 200, left: 24 });

  useEffect(() => {
    const measure = () => {
      const wide = matchMedia("(min-width: 1024px)").matches;
      const text = top.current!;
      setInsets({
        top: wide ? 40 : text.offsetHeight, bottom: bottom.current!.offsetHeight,
        left: wide ? text.offsetWidth - 10 : 10, right: wide ? (open ? PANEL + 24 : 56) : 10,
      });
    };
    measure();
    const o = new ResizeObserver(measure);
    o.observe(top.current!);
    o.observe(bottom.current!);
    return () => o.disconnect();
  }, [open]);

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

  const count = countAt(t, now);
  const seen = useMemo(() => t.articles.slice(0, count), [t, count]);
  const newestFirst = useMemo(() => seen.filter((a) => !stance || a.stance === stance).reverse(), [seen, stance]);
  const places = useMemo(() => new Set(seen.map((a) => a.country).filter(Boolean)).size, [seen]);
  const unlocated = useMemo(() => t.articles.filter((a) => !a.country).length, [t]);
  const n = frameAt(track, now);
  const frame = track[n]!;

  const scrub = useCallback((ms: number) => {
    setRunning(false);
    setNow(ms);
  }, []);
  const step = (ms: number) => {
    setNow(ms);
    setSaid(`${stamp(ms)}. ${countAt(t, ms)} articles so far. ${track[frameAt(track, ms)]!.text}`);
  };
  const toggle = () => {
    if (playing) return setRunning(false);
    if (now >= t.end) setNow(t.start);
    setRunning(true);
  };
  const select = useCallback((id: string | null) => {
    setArticle(id);
    if (!id) return;
    setRunning(false);
    setOpen(true);
  }, []);
  const close = useCallback(() => {
    setOpen(false);
    setArticle(null);
    sources.current?.focus({ preventScroll: true });
  }, []);

  const checked = moment && now >= moment.by;
  const during = moment && !checked && now > moment.from;

  return (
    <main>
      <section aria-label="Map of the spread" className="relative h-dvh min-h-[680px] overflow-hidden bg-ink">
        <div className="absolute inset-0">
          <SpreadMap
            t={t} countries={data.countries} links={data.links} now={now} moving={playing} stance={stance} selected={article}
            showConfirmed={confirmed} showPossible={possible} moment={moment} insets={insets} still={reduced} onSelect={select}
          />
        </div>

        <div
          ref={top}
          className="pointer-events-none absolute inset-x-0 top-0 z-10 bg-linear-to-b from-ink from-85% to-transparent px-4 pt-4 pb-4 md:px-6 lg:inset-x-auto lg:bottom-0 lg:left-0 lg:w-[430px] lg:bg-linear-to-r lg:from-60% lg:pt-6 lg:pr-14 lg:pl-8"
        >
          <p className="font-serif text-lg">The Lie Map <span className="ml-2 font-sans text-xs text-muted lg:text-sm">Demo, not yet reviewed</span></p>
          <h1 className={`mt-2 max-w-[640px] text-sm text-muted transition-opacity duration-500 lg:mt-10 lg:text-base ${n === 0 ? "opacity-0" : ""}`}>
            The claim: “{data.claim}”
          </h1>
          <div className="mt-2 max-w-[640px] lg:mt-4">
            <ClaimWords text={frame.text} words={words[n]!} lang={data.claim_lang} still={reduced} />
          </div>
          <motion.div layout={reduced ? false : "position"} transition={{ duration: 0.5 }} className="max-w-[640px] text-sm lg:mt-5">
          <p className="mt-1 min-h-10 text-muted lg:min-h-0">
            {n === 0
              ? `This is the claim we searched for.${!t.canAnimate ? "" : reduced ? " Use Next day to see how headlines worded it." : " Press Play to see how headlines worded it."}`
              : `Most-used English headline, ${short.format(frame.from)} to ${hour.format(Math.min(frame.from + WINDOW, t.end))} UTC. Seen ${frame.articles.length} times. New words are underlined.`}
          </p>
          <div className="mt-1.5 min-h-10 lg:mt-5">
            {checked ? (
              <motion.p initial={reduced ? false : { opacity: 0 }} animate={{ opacity: 1 }} transition={{ duration: 0.6 }} data-testid="fact-check">
                <span aria-hidden="true" className="text-debunks">◆ </span>
                First dated fact-check:{" "}
                <a className="pointer-events-auto underline" href={moment.check.url} target="_blank" rel="noopener noreferrer nofollow">{moment.check.publisher}</a>,{" "}
                {day.format(moment.by - 1)}. Their rating: “{moment.check.rating ?? "none given"}”
              </motion.p>
            ) : during ? (
              <p className="text-muted">The first dated fact-check came out at some time on this day.</p>
            ) : (
              <p className="text-muted">{moment ? "No dated fact-check yet." : "No published fact-check found. That does not mean the claim is true or false."}</p>
            )}
          </div>
          </motion.div>
        </div>

        <button
          ref={sources} className="btn absolute top-3 right-3 z-10 text-sm lg:top-5 lg:right-5" aria-expanded={open}
          onClick={() => {
            setArticle(null);
            setOpen(true);
          }}
        >
          Sources
        </button>

        <div ref={bottom} className={`absolute inset-x-0 bottom-0 z-10 bg-linear-to-t from-ink from-75% to-transparent px-4 pt-6 pb-3 md:px-6 lg:px-8 ${open ? "lg:right-[400px]" : ""}`}>
          <fieldset className="flex flex-wrap items-center text-[13px] lg:gap-1 lg:text-sm">
            <legend className="sr-only">Show articles that</legend>
            {[null, ...SHOWN].map((s) => (
              <label
                key={s ?? "all"}
                className="cursor-pointer rounded border border-transparent px-1.5 py-1 transition-colors lg:px-2 lg:py-1.5 duration-150 hover:border-line has-checked:border-line has-checked:bg-ink-2 has-focus-visible:outline-2 has-focus-visible:outline-paper"
              >
                <input type="radio" name="stance" className="sr-only" checked={stance === s} onChange={() => setStance(s)} />
                {s && <span aria-hidden="true" className={STANCES[s].text}>{STANCES[s].symbol} </span>}
                {s ? STANCES[s].label : "All"}{" "}
                <span className="font-mono text-muted tabular-nums">{s ? seen.filter((a) => a.stance === s).length : seen.length}</span>
              </label>
            ))}
            <span className="hidden h-5 w-px bg-line lg:mx-2 lg:block" />
            <label className="flex cursor-pointer items-center gap-2 px-1.5 py-1 lg:px-2 lg:py-1.5">
              <input type="checkbox" className="accent-paper" checked={confirmed} onChange={(e) => setConfirmed(e.target.checked)} />
              <span aria-hidden="true" className="w-5 border-t-2 border-paper" />Confirmed links
            </label>
            <label className="flex cursor-pointer items-center gap-2 px-1.5 py-1 lg:px-2 lg:py-1.5">
              <input type="checkbox" className="accent-paper" checked={possible} onChange={(e) => setPossible(e.target.checked)} />
              <span aria-hidden="true" className="w-5 border-t-2 border-dashed border-paper" /><span>Possible links<span className="hidden md:inline">, same headline</span></span>
            </label>
          </fieldset>

          {t.canAnimate ? (
            <section aria-label="Timeline" className="mt-2">
              <div className="mb-2 flex items-center gap-x-3 lg:gap-x-4">
                {reduced ? (
                  <div className="flex gap-2">
                    <button className="btn" onClick={() => step(t.start)}>Start</button>
                    <button className="btn" disabled={now >= t.end} onClick={() => step(nextDayStop(t, now))}>Next day</button>
                  </div>
                ) : (
                  <>
                    <button
                      className="w-[5.5rem] shrink-0 cursor-pointer rounded bg-paper px-4 py-2 font-semibold text-ink transition-colors duration-150 hover:bg-white"
                      onClick={toggle}
                    >
                      {playing ? "Pause" : now >= t.end ? "Replay" : "Play"}
                    </button>
                    <label className="flex items-center gap-2 text-sm">
                      <span className="sr-only md:not-sr-only">Speed</span>
                      <select className="rounded border border-line bg-ink-2 px-2 py-2" value={speed} onChange={(e) => setSpeed(Number(e.target.value))}>
                        {[0.5, 1, 2, 4].map((s) => <option key={s} value={s}>{s}×</option>)}
                      </select>
                    </label>
                  </>
                )}
                <div className="lg:flex lg:gap-4">
                <output className="block font-mono text-[13px] whitespace-nowrap tabular-nums lg:text-sm" data-testid="clock">{stamp(now)}</output>
                <p className="text-[13px] whitespace-nowrap tabular-nums lg:text-sm">
                  <span data-testid="count">{seen.length}</span> articles, {places} {places === 1 ? "country" : "countries"}
                </p>
                </div>
              </div>
              <Scrubber t={t} volume={volume} now={now} stamp={stamp(now)} moment={moment} onScrub={scrub} />
            </section>
          ) : (
            <p role="status" className="my-3 rounded border border-line bg-ink-2 p-4">
              Not enough evidence. Only {t.articles.length} {t.articles.length === 1 ? "source was" : "sources were"} found, so no
              spread is played.
            </p>
          )}
          <p className="text-xs leading-relaxed text-muted">
            Each mark is one article, at its <strong className="text-paper">publisher’s country</strong>, not where readers were.{" "}
            <span className="hidden md:inline">
              Marks fill outward in the order seen. {unlocated > 0 && `${unlocated} with an unknown country are not on the map. `}
            </span>
            Social media and private messages are not included. <Link className="text-paper underline underline-offset-2" href="/methods">How this works</Link>
          </p>
        </div>

        <AnimatePresence>
          {open && (
            <SourcesPanel
              key="panel" data={data} visible={newestFirst} article={t.articles.find((a) => a.id === article)} country={country}
              stamp={stampIso} still={reduced} onCountry={setCountry} onArticle={setArticle} onClose={close}
            />
          )}
        </AnimatePresence>
        <p role="status" className="sr-only">{said}</p>
      </section>

      <div className="mx-auto max-w-[1240px] px-4 py-10 md:px-6 lg:px-8">
        <Findings data={data} />
      </div>
    </main>
  );
}
