import { useState } from "react";
import type { Article, Investigation } from "@/lib/investigation";

const day = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" });
const time = new Intl.DateTimeFormat("en-GB", { day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit", timeZone: "UTC" });
const EVIDENCE = { hyperlink: "Links to it", "named-credit": "Credits it by name", "near-identical-text": "Nearly the same headline" };

function Source({ a }: { a: Article }) {
  return (
    <a className="underline wrap-anywhere" href={a.url} target="_blank" rel="noopener noreferrer nofollow">{a.publisher}</a>
  );
}

function lagText(lag: NonNullable<Investigation["measures"]["truth_lag"]>) {
  const f = (h: number) => (h < 48 ? `${h} hours` : `${Math.round(h / 24)} days`);
  return lag.min_hours === 0 ? `Under ${f(lag.max_hours)}` : `${f(lag.min_hours)} to ${f(lag.max_hours)}`;
}

export function Findings({ data }: { data: Investigation }) {
  const [all, setAll] = useState(false);
  const { measures: m, links, variants, story } = data;
  const byId = new Map(data.articles.map((a) => [a.id, a]));
  const confirmed = links.filter((l) => l.confidence === "confirmed");
  const possible = links.length - confirmed.length;
  const shown = all ? confirmed : confirmed.slice(0, 8);

  const facts: [string, string, string][] = [
    ["Independent publishers", m.independent_publishers.toLocaleString("en-GB"), `Of ${m.publishers.toLocaleString("en-GB")} publishers. The rest only ran a headline another had already used.`],
    ["Publisher countries", String(m.countries), "Where the publisher is based."],
    ["Peak day", m.peak_day ? day.format(Date.parse(m.peak_day.day)) : "None", m.peak_day ? `${m.peak_day.articles} articles, UTC.` : ""],
    ["Truth lag", m.truth_lag ? lagText(m.truth_lag) : "Unknown", m.truth_lag
      ? "From first seen in our sources to the first dated fact-check. Fact-checks give only a day, so this is a range."
      : "No fact-check dated after the claim was first seen."],
  ];

  return (
    <>
      <section className="mt-10 border-t border-line pt-6">
        <h2 className="font-serif text-2xl">What the sources show</h2>
        <ul className="mt-3 max-w-[70ch] space-y-2">
          {story.map((s) => (
            <li key={s.text}>
              {s.text} <span className="text-sm text-muted">({s.source_ids.length.toLocaleString("en-GB")} {s.source_ids.length === 1 ? "source" : "sources"})</span>
            </li>
          ))}
        </ul>
        <dl className="mt-6 grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
          {facts.map(([k, v, note]) => (
            <div key={k}>
              <dt className="text-sm text-muted">{k}</dt>
              <dd className="font-serif text-2xl">{v}</dd>
              <dd className="mt-1 text-sm text-muted">{note}</dd>
            </div>
          ))}
        </dl>
      </section>

      <div className="mt-10 grid gap-10 border-t border-line pt-6 lg:grid-cols-2">
        <section>
          <h2 className="font-serif text-2xl">How the wording varied</h2>
          <p className="mt-2 text-sm text-muted">
            {variants.length === 0
              ? "Not enough different headlines to group."
              : "Groups of similar headlines across languages. They are approximate and overlap. The headline shown is a typical one."}
          </p>
          <ol className="mt-2 divide-y divide-line">
            {variants.map((v) => (
              <li key={v.id} className="py-3">
                <p className="font-serif text-lg leading-snug wrap-anywhere" lang={v.lang ?? undefined} dir="auto">{v.wording}</p>
                <p className="mt-1 text-sm text-muted">
                  {v.articles.length} articles · group first seen {time.format(Date.parse(v.first_seen))} UTC
                </p>
                {v.changes.length > 0 && (
                  <p className="mt-1 text-sm">Compared with the earliest group: {v.changes.map((c) => c.detail).join(", ")}.</p>
                )}
              </li>
            ))}
          </ol>
        </section>
        <section>
          <h2 className="font-serif text-2xl">Evidence of who followed whom</h2>
          <p className="mt-2 text-sm text-muted">
            {confirmed.length} confirmed by a link or a named credit. Another {possible} pairs only share nearly the same headline.
            Those are possible, not confirmed, and are not listed.
          </p>
          <ul className="mt-2 divide-y divide-line">
            {shown.map((l) => {
              const target = byId.get(l.target_article)!;
              const source = l.source_article ? byId.get(l.source_article) : undefined;
              return (
                <li key={`${l.source_article ?? l.source_name}-${l.target_article}`} className="py-3">
                  <Source a={target} /> <span aria-hidden="true">→</span><span className="sr-only">refers to</span>{" "}
                  {source ? <Source a={source} /> : l.source_name}
                  <p className="text-sm text-muted">{EVIDENCE[l.evidence]} · seen {time.format(Date.parse(target.seen))} UTC</p>
                </li>
              );
            })}
          </ul>
          {confirmed.length > 8 && (
            <button className="mt-3 cursor-pointer rounded border border-line px-3 py-2 hover:bg-ink-2" onClick={() => setAll((x) => !x)}>
              {all ? "Show fewer" : `Show all ${confirmed.length}`}
            </button>
          )}
        </section>
      </div>
    </>
  );
}
