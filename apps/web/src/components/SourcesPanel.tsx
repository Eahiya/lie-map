import { motion } from "motion/react";
import { useEffect, useRef, useState } from "react";
import type { Article, Investigation } from "@/lib/investigation";
import { reason, STANCES, strength } from "@/lib/stance";

const PAGE = 25;
const EVIDENCE = { hyperlink: "Links to", "named-credit": "Credits", "near-identical-text": "Nearly the same headline as" };

export function StanceLabel({ a }: { a: Article }) {
  return (
    <>
      <span aria-hidden="true" className={STANCES[a.stance].text}>{STANCES[a.stance].symbol} </span>
      {STANCES[a.stance].label}
    </>
  );
}

function Headline({ a, size }: { a: Article; size: string }) {
  return (
    <a
      className={`font-serif leading-snug wrap-anywhere underline decoration-line underline-offset-4 hover:decoration-paper ${size}`}
      href={a.url} dir="auto" lang={a.lang ?? undefined} target="_blank" rel="noopener noreferrer nofollow"
    >
      {a.title ?? a.url}
    </a>
  );
}

export function SourcesPanel({ data, visible, article, country, stamp, still, onCountry, onArticle, onClose }: {
  data: Investigation;
  /** Articles shown so far, newest first. */
  visible: Article[];
  article: Article | undefined;
  country: string | null;
  stamp: (iso: string) => string;
  still: boolean;
  onCountry: (code: string | null) => void;
  onArticle: (id: string) => void;
  onClose: () => void;
}) {
  const heading = useRef<HTMLHeadingElement>(null);
  const body = useRef<HTMLDivElement>(null);
  const [limit, setLimit] = useState(PAGE);
  useEffect(() => {
    heading.current?.focus({ preventScroll: true });
  }, []);
  // Braces matter: scrollTo now returns a promise in some browsers, and an effect must not return one.
  useEffect(() => {
    body.current?.scrollTo(0, 0);
  }, [article?.id]);

  const names = new Map(data.countries.map((c) => [c.code, c.name]));
  const byId = new Map(data.articles.map((a) => [a.id, a]));
  const counts = new Map<string, number>();
  for (const a of visible) if (a.country) counts.set(a.country, (counts.get(a.country) ?? 0) + 1);
  const list = country ? visible.filter((a) => a.country === country) : visible;
  const evidence = article ? data.links.filter((l) => l.target_article === article.id) : [];
  const place = (a: Article) => (a.country ? names.get(a.country) : "Country unknown");
  const off = { opacity: 0, x: 40 };

  return (
    <motion.aside
      aria-label="Sources" data-testid="panel"
      initial={still ? false : off} animate={{ opacity: 1, x: 0 }} exit={still ? { opacity: 1, transition: { duration: 0 } } : off}
      transition={{ duration: 0.4, ease: [0.3, 0, 0.15, 1] }}
      onKeyDown={(e) => e.key === "Escape" && onClose()}
      className="pointer-events-auto absolute inset-x-0 bottom-0 z-20 flex h-[72%] flex-col border-t border-line bg-ink-2 lg:inset-x-auto lg:inset-y-0 lg:right-0 lg:h-auto lg:w-[400px] lg:border-t-0 lg:border-l"
    >
      <div className="flex items-center justify-between gap-4 px-5 pt-4 pb-3">
        <h2 ref={heading} tabIndex={-1} className="font-serif text-2xl outline-none">{article ? "This article" : "Sources so far"}</h2>
        <button className="btn" onClick={onClose}>Close</button>
      </div>
      <div ref={body} className="min-h-0 flex-1 overflow-y-auto px-5 pb-6" tabIndex={0} role="region" aria-label="Source details">
        {article && (
          <div className="mb-6 border-b border-line pb-6" data-testid="detail">
            <Headline a={article} size="text-xl" />
            <dl className="mt-4 grid grid-cols-[auto_1fr] gap-x-4 gap-y-2 text-sm [&_dt]:text-muted">
              <dt>Stance</dt>
              <dd><StanceLabel a={article} /></dd>
              <dt>Why</dt>
              <dd dir="auto">{reason(article)}</dd>
              <dt>Confidence</dt>
              <dd>{strength(article)}{article.decided_by === "rule" && ". Not a measured accuracy."}</dd>
              <dt>Publisher</dt>
              <dd className="wrap-anywhere">{article.publisher}, {place(article)}</dd>
              <dt>Seen</dt>
              <dd className="font-mono tabular-nums">{stamp(article.seen)}</dd>
              {evidence.length > 0 && <dt>Evidence</dt>}
              {evidence.length > 0 && (
                <dd>
                  <ul className="space-y-1">
                    {evidence.map((l) => {
                      const s = l.source_article ? byId.get(l.source_article) : undefined;
                      return (
                        <li key={`${l.source_article ?? l.source_name}${l.evidence}`}>
                          {EVIDENCE[l.evidence]}{" "}
                          {s ? <button className="cursor-pointer underline wrap-anywhere" onClick={() => onArticle(s.id)}>{s.publisher}</button> : l.source_name}
                          {" "}<span className="text-muted">({l.confidence})</span>
                        </li>
                      );
                    })}
                  </ul>
                </dd>
              )}
            </dl>
          </div>
        )}
        <label className="block text-sm">
          Publisher country
          <select
            className="mt-1 block w-full rounded border border-line bg-ink px-2 py-2.5" value={country ?? ""}
            onChange={(e) => {
              setLimit(PAGE);
              onCountry(e.target.value || null);
            }}
          >
            <option value="">All countries ({visible.length})</option>
            {country && !counts.has(country) && <option value={country}>{names.get(country)} (0)</option>}
            {[...counts].sort((a, b) => b[1] - a[1]).map(([c, n]) => <option key={c} value={c}>{names.get(c)} ({n})</option>)}
          </select>
        </label>
        {list.length === 0 && (
          <p className="mt-4 text-muted">{country ? "Nothing from this country yet." : "Nothing seen yet. Press Play or move the timeline."}</p>
        )}
        <ol className="mt-2 divide-y divide-line">
          {list.slice(0, limit).map((a) => (
            <li key={a.id} className="py-4">
              <Headline a={a} size="text-lg" />
              <p className="mt-1.5 text-sm"><StanceLabel a={a} /></p>
              <p className="mt-0.5 text-sm text-muted wrap-anywhere">{a.publisher}, {place(a)}</p>
              <p className="mt-0.5 flex flex-wrap items-center justify-between gap-2 text-xs text-muted">
                <span className="font-mono tabular-nums">{stamp(a.seen)}</span>
                <button
                  className="cursor-pointer py-1 text-sm text-paper underline" aria-label={`Details for ${a.publisher}: ${a.title ?? ""}`}
                  onClick={() => onArticle(a.id)}
                >
                  Details
                </button>
              </p>
            </li>
          ))}
        </ol>
        {list.length > limit && (
          <button className="btn mt-3 w-full" onClick={() => setLimit((l) => l + 100)}>Show more ({list.length - limit} left)</button>
        )}
      </div>
    </motion.aside>
  );
}
