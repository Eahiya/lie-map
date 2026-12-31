import { SHOWN, type Stance, STANCES } from "@/lib/stance";

export interface ClassScore { precision: number | null; recall: number | null; f1: number | null; n: number; predicted: number }
interface Score { n: number; macro_f1: number; range_95: [number, number]; majority_baseline: { label: string; macro_f1: number } }
export interface Evaluation {
  status: "waiting-for-labels" | "scored";
  needed: number;
  sampled: number;
  labelled: number;
  claims: Record<string, { claim: string; sampled: number; labelled: number }>;
  rules_unchanged_since_sampling: boolean;
  undecidable?: number;
  stance?: Score & { per_class: Record<string, ClassScore>; confusion: Record<string, Record<string, number>> };
  relevance?: ClassScore & { total: number; keyword_baseline: ClassScore };
  repeats_sent_to_a_person?: { n: number; flagged: number };
  by_claim?: Record<string, Score>;
  by_language?: Record<string, Score>;
}

const num = (x: number | null | undefined) => (x == null ? "none" : x.toFixed(2));
const cell = "py-2 pr-5 text-left align-top";
const digits = `${cell} whitespace-nowrap font-mono tabular-nums`;

function Name({ s }: { s: string }) {
  const d = STANCES[s as Stance];
  return <><span aria-hidden="true" className={d.text}>{d.symbol} </span>{d.label}</>;
}

export function Table({ caption, head, children }: { caption: string; head: string[]; children: React.ReactNode }) {
  return (
    <div className="mt-5 overflow-x-auto" tabIndex={0} role="region" aria-label={caption}>
      <table className="w-full min-w-[520px] text-sm">
        <caption className="pb-2 text-left text-muted">{caption}</caption>
        <thead className="border-b border-line text-muted">
          <tr>{head.map((h) => <th key={h} scope="col" className={`${cell} font-normal`}>{h}</th>)}</tr>
        </thead>
        <tbody className="divide-y divide-line">{children}</tbody>
      </table>
    </div>
  );
}

function ScoreRow({ name, s }: { name: React.ReactNode; s: Score }) {
  return (
    <tr>
      <th scope="row" className={`${cell} font-normal`}>{name}</th>
      <td className={digits}>{num(s.macro_f1)}</td>
      <td className={digits}>{num(s.range_95[0])} to {num(s.range_95[1])}</td>
      <td className={digits}>{num(s.majority_baseline.macro_f1)}</td>
      <td className={digits}>{s.n}</td>
    </tr>
  );
}

export function Accuracy({ e }: { e: Evaluation }) {
  if (e.status !== "scored" || !e.stance || !e.relevance)
    return (
      <div data-testid="no-scores">
        <p className="mt-3 text-lg">We have no accuracy figure yet.</p>
        <p className="mt-2">
          {e.sampled} headlines about {Object.keys(e.claims).length} other claims are waiting for a person to label them, and{" "}
          {e.labelled} {e.labelled === 1 ? "has" : "have"} been labelled. Scores appear here once {e.needed} are done. The rules
          were fixed before these headlines were collected.
        </p>
      </div>
    );
  const cols = [...SHOWN, "unrelated" as Stance];
  const r = e.repeats_sent_to_a_person!;
  return (
    <div data-testid="scores">
      <p className="mt-3">
        A person labelled {e.labelled} headlines about {Object.keys(e.claims).length} claims the rules had never seen. In{" "}
        {e.undecidable} the headline was not enough to decide, so {e.stance.n} are scored. F1 runs from 0 to 1, and macro F1 counts
        every stance equally.
      </p>
      {!e.rules_unchanged_since_sampling && (
        <p role="note" className="mt-3 rounded border border-line bg-ink-2 p-3">
          The rules changed after these headlines were chosen, so this is not a clean test.
        </p>
      )}
      <Table caption="Stance, rules against always guessing the most common stance" head={["Headlines", "Macro F1", "95% range", "Baseline", "Sample"]}>
        <ScoreRow name="All" s={e.stance} />
        {Object.entries(e.by_claim!).map(([k, s]) => <ScoreRow key={k} name={e.claims[k]!.claim} s={s} />)}
        {Object.entries(e.by_language!).map(([k, s]) => <ScoreRow key={k} name={k === "English" ? "English only" : "Other languages"} s={s} />)}
      </Table>
      <Table caption="Each stance" head={["Stance", "Precision", "Recall", "F1", "Sample"]}>
        {Object.entries(e.stance.per_class).map(([s, c]) => (
          <tr key={s}>
            <th scope="row" className={`${cell} font-normal`}><Name s={s} /></th>
            <td className={digits}>{num(c.precision)}</td><td className={digits}>{num(c.recall)}</td>
            <td className={digits}>{num(c.f1)}</td><td className={digits}>{c.n}</td>
          </tr>
        ))}
      </Table>
      <p className="mt-3 text-sm text-muted">
        The rules never say “repeats”, so its score is 0 by design. Of {r.n} headlines a person labelled as repeating a claim,
        the rules sent {r.flagged} to a person to decide.
      </p>
      <Table caption={`Where the rules went wrong (${e.stance.n} headlines). Rows are the person’s label, columns are the rules’.`} head={["", ...cols.map((c) => STANCES[c].label)]}>
        {Object.entries(e.stance.confusion).map(([t, row]) => (
          <tr key={t}>
            <th scope="row" className={`${cell} font-normal`}><Name s={t} /></th>
            {cols.map((c) => <td key={c} className={`${digits} ${c === t ? "font-semibold text-paper" : "text-muted"}`}>{row[c] ?? 0}</td>)}
          </tr>
        ))}
      </Table>
      <Table caption="Relevance, rules against keeping every keyword match" head={["Method", "Precision", "Recall", "F1", "Sample"]}>
        {([["Rules", e.relevance], ["Keywords only", e.relevance.keyword_baseline]] as const).map(([n, c]) => (
          <tr key={n}>
            <th scope="row" className={`${cell} font-normal`}>{n}</th>
            <td className={digits}>{num(c.precision)}</td><td className={digits}>{num(c.recall)}</td>
            <td className={digits}>{num(c.f1)}</td><td className={digits}>{e.relevance!.total}</td>
          </tr>
        ))}
      </Table>
      <p className="mt-3 text-sm text-muted">
        Keyword recall is always 1, because only headlines that matched the keywords could be chosen. Articles the keywords missed are not measured.
      </p>
    </div>
  );
}
