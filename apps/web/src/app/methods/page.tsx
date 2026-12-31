import { readFileSync } from "node:fs";
import { join } from "node:path";
import type { Metadata } from "next";
import Link from "next/link";
import { Accuracy, type Evaluation, Table } from "@/components/Accuracy";

export const metadata: Metadata = { title: "Methods | The Lie Map", description: "How The Lie Map works, how accurate it is, and what it cannot see." };

const read = <T,>(path: string) => JSON.parse(readFileSync(join(process.cwd(), "../..", path), "utf8")) as T;

interface DevCheck {
  held_out: Record<string, { n: number; stance_macro_f1: number; stance_macro_f1_majority_baseline: number; relevance_f1: number; relevance_f1_keyword_baseline: number }>;
}
interface TimelineCheck {
  how: string;
  rows: { topic: string; ours: string; theirs: string; verdict: "agrees" | "differs" | "missing"; why: string; source: string; url: string }[];
}
const DEV_NAMES: Record<string, string> = {
  pentagon: "An explosion near the Pentagon", "5g": "5G causes the coronavirus", note2000: "India’s ₹2000 note has a GPS chip",
};
const VERDICT = { agrees: "Matches", differs: "Differs", missing: "We miss this" };
const td = "py-2 pr-5 font-mono tabular-nums";

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return <section className="mt-12 border-t border-line pt-8 [&_p]:max-w-[68ch]"><h2 className="font-serif text-2xl md:text-3xl">{title}</h2>{children}</section>;
}

export default function Methods() {
  const evaluation = read<Evaluation>("docs/evaluation.json");
  const dev = read<DevCheck>("docs/phase2-dev-check.json");
  const timeline = read<TimelineCheck>("case-files/pentagon/timeline-check.json");
  return (
    <main className="mx-auto max-w-[920px] px-4 py-8 leading-relaxed md:px-6 lg:py-12">
      <Link href="/" className="font-serif text-lg underline underline-offset-4">The Lie Map</Link>
      <h1 className="mt-10 max-w-[18ch] font-serif text-4xl leading-tight md:text-5xl">How this works, and where it fails</h1>
      <p className="mt-5 max-w-[60ch] text-lg">
        The Lie Map shows when a claim appeared in public news sources and what fact-checkers said about it. It does not decide
        what is true, and it cannot tell where a claim began.
      </p>

      <Section title="How a case is made">
        <ol className="mt-4 max-w-[68ch] list-decimal space-y-3 pl-6 marker:text-muted">
          <li><strong>Collect.</strong> We search the headlines and web addresses in GDELT’s news archive for the claim’s keywords, in many languages, within a set range of dates.</li>
          <li><strong>Filter.</strong> Two small language models compare each headline with the claim. Headlines that do not mention it are left out.</li>
          <li><strong>Label the stance.</strong> A visible list of words such as “hoax” or “fake” is checked first, then a language model. When neither is sure, the label is “unclear”.</li>
          <li><strong>Ask a person.</strong> The rules never say that an article repeats a claim. A wrong label would accuse a publisher, so a person has to decide.</li>
          <li><strong>Group copies.</strong> Nearly identical headlines count as one independent report.</li>
          <li><strong>Find links.</strong> A hyperlink or a named news agency is a confirmed link. A matching headline alone is only a possible one.</li>
          <li><strong>Add fact-checks.</strong> Ratings come from named fact-checkers, in their own words.</li>
        </ol>
      </Section>

      <Section title="How accurate it is">
        <Accuracy e={evaluation} />
        <details className="mt-8 rounded border border-line px-4 py-3">
          <summary className="cursor-pointer">Results from development, which are not a fair test</summary>
          <p className="mt-3 text-sm text-muted">
            Claude labelled these headlines and had read many of them before writing the word list. They helped choose the method.
            They do not show how it does on new claims.
          </p>
          <Table caption="F1 scores, with each claim’s settings chosen on the other two" head={["Claim", "Stance", "Baseline", "Relevance", "Keywords only", "Sample"]}>
            {Object.entries(dev.held_out).map(([k, d]) => (
              <tr key={k}>
                <th scope="row" className="py-2 pr-5 text-left font-normal">{DEV_NAMES[k]}</th>
                {[d.stance_macro_f1, d.stance_macro_f1_majority_baseline, d.relevance_f1, d.relevance_f1_keyword_baseline].map((x, i) => <td key={i} className={td}>{x.toFixed(2)}</td>)}
                <td className={td}>{d.n}</td>
              </tr>
            ))}
          </Table>
        </details>
      </Section>

      <Section title="What did not work">
        <ul className="mt-4 max-w-[68ch] list-disc space-y-2 pl-6">
          <li>A smaller language model was close to guessing, so we replaced it.</li>
          <li>Letting the model say “repeats” was right in 3 of 12 cases in development, so we took that label away from it.</li>
          <li>Grouping headlines by meaning first grouped them by language. The groups are still loose.</li>
        </ul>
      </Section>

      <Section title="The Pentagon case against published reports">
        <p className="mt-3 text-muted">{timeline.how}</p>
        <dl className="mt-4 divide-y divide-line">
          {timeline.rows.map((r) => (
            <div key={r.topic} className="grid gap-x-8 gap-y-2 py-5 md:grid-cols-[190px_1fr]">
              <dt><span className="font-serif text-lg">{r.topic}</span><br /><span className="text-sm text-muted">{VERDICT[r.verdict]}</span></dt>
              <dd className="space-y-2">
                <p><span className="text-muted">Our map:</span> {r.ours}</p>
                <p><span className="text-muted">Published:</span> {r.theirs}{" "}
                  <a className="underline underline-offset-4" href={r.url} target="_blank" rel="noopener noreferrer">{r.source}</a></p>
                <p>{r.why}</p>
              </dd>
            </div>
          ))}
        </dl>
      </Section>

      <Section title="What it cannot see">
        <ul className="mt-4 max-w-[68ch] list-disc space-y-2 pl-6">
          <li>Social media and private messages are not included. Many claims start there, so “first seen” is not the origin.</li>
          <li>Only pages that GDELT archived are searched. The time shown is when it archived the page.</li>
          <li>Only headlines are read. An article can debunk a claim under a neutral headline.</li>
          <li>A mark shows the publisher’s country, not where its readers were. Some countries may be wrong.</li>
          <li>Fact-checks come from one open feed that misses many. If we find none, that does not mean a claim is true or false.</li>
        </ul>
      </Section>

      <Section title="Report a mistake">
        <p className="mt-3">
          If a label, country, date or link is wrong, <a className="underline underline-offset-4" href="https://github.com/Eahiya/lie-map/issues/new" target="_blank" rel="noopener noreferrer">open an issue on GitHub</a>{" "}
          with the article’s address and what should change. You need a GitHub account, and the report is public.
        </p>
      </Section>
    </main>
  );
}
