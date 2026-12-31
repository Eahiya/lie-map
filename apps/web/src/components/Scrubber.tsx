import { memo } from "react";
import { SHOWN, type Stance, STANCES } from "@/lib/stance";
import { DAY, HOUR, type Timeline } from "@/lib/timeline";
import type { Moment } from "@/lib/wording";

const dayName = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short", timeZone: "UTC" });
/** Bottom to top, so the rarer stances sit on the baseline where they stay visible. */
const ORDER: Stance[] = ["repeats", "reports-neutrally", "unclear", "questions-or-debunks"];

const Bars = memo(function Bars({ volume, peak }: { volume: Record<Stance, number>[]; peak: number }) {
  return (
    <svg className="absolute inset-0 h-full w-full" viewBox={`0 0 ${volume.length} ${peak}`} preserveAspectRatio="none" aria-hidden="true">
      {volume.map((v, i) => {
        let y = peak;
        return ORDER.map((s) => {
          if (!v[s]) return null;
          y -= v[s];
          return <rect key={`${i}${s}`} x={i + 0.12} width={0.76} y={y} height={v[s]} fill={`rgb(${STANCES[s].rgb.join(" ")})`} />;
        });
      })}
    </svg>
  );
});

export function Scrubber({ t, volume, now, stamp, moment, onScrub }: {
  t: Timeline;
  volume: Record<Stance, number>[];
  now: number;
  stamp: string;
  moment: Moment | null;
  onScrub: (ms: number) => void;
}) {
  const span = t.end - t.start;
  const pct = (ms: number) => `${(100 * (Math.min(Math.max(ms, t.start), t.end) - t.start)) / span}%`;
  const totals = volume.map((v) => SHOWN.reduce((n, s) => n + v[s], 0));
  const peak = Math.max(1, ...totals);
  const days: number[] = [];
  for (let d = Math.ceil(t.start / DAY) * DAY; d < t.end; d += DAY) days.push(d);
  const inRange = moment && moment.from < t.end;

  return (
    <div>
      <div className="relative h-16 border-b border-line lg:h-[72px]">
        {inRange && (
          <div className="absolute inset-y-0 bg-debunks/12" style={{ left: pct(moment.from), right: `calc(100% - ${pct(moment.by)})` }} />
        )}
        <div className="absolute inset-x-0 top-3.5 bottom-0"><Bars volume={volume} peak={peak} /></div>
        <div className="absolute inset-y-0 right-0 bg-ink/70" style={{ left: pct(now) }} />
        {inRange && moment.by <= t.end && (
          <p
            className="absolute top-0 -translate-x-1.5 text-xs leading-none text-debunks"
            style={{ left: pct(moment.by) }} aria-hidden="true"
          >
            ◆ <span className="text-paper">First fact-check, at the latest</span>
          </p>
        )}
        {days.map((d) => <div key={d} className="absolute inset-y-0 w-px bg-line" style={{ left: pct(d) }} />)}
        <input
          type="range" className="scrub absolute -inset-x-1.5 inset-y-0 h-full w-[calc(100%+12px)]" aria-label="Time"
          aria-valuetext={stamp} min={t.start} max={t.end} step={60_000} value={now}
          onChange={(e) => onScrub(Number(e.target.value))}
          onKeyDown={(e) => {
            const by = { ArrowRight: 1, ArrowUp: 1, ArrowLeft: -1, ArrowDown: -1, PageUp: 6, PageDown: -6 }[e.key];
            if (!by) return;
            e.preventDefault();
            onScrub(Math.min(t.end, Math.max(t.start, now + by * HOUR)));
          }}
        />
      </div>
      <div className="relative mt-1 h-5 font-mono text-xs text-muted tabular-nums" aria-hidden="true">
        {days.map((d) => (
          <span key={d} className="absolute pl-1 whitespace-nowrap" style={{ left: pct(d) }}>{dayName.format(d)}</span>
        ))}
      </div>
      <p className="sr-only">Articles seen per hour, split by stance. The busiest hour had {peak}.</p>
    </div>
  );
}
