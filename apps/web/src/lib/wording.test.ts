import { describe, expect, it } from "vitest";
import { make } from "./testing";
import { buildTimeline, HOUR } from "./timeline";
import { factCheckMoment, frameAt, trackWords, wordingTrack } from "./wording";

const claim = "A photo shows an explosion near the Pentagon";
const at = (h: number) => new Date(Date.UTC(2023, 4, 22, h, 5)).toISOString();

describe("wordingTrack", () => {
  const t = buildTimeline([
    make({ id: "1", title: "Fake explosion photo at Pentagon - RTHK", copy_group: "1", seen: at(1) }),
    make({ id: "2", title: "Fake explosion photo at Pentagon", copy_group: "1", seen: at(2) }),
    make({ id: "3", title: "Pentagon explosion photo rattles stocks", copy_group: "3", seen: at(3) }),
    make({ id: "4", title: "Pentagon explosion photo rattles stocks", copy_group: "3", seen: at(7) }),
    make({ id: "5", title: "Pentagon explosion photo rattles stocks", copy_group: "3", seen: at(8) }),
    make({ id: "6", title: "Esplosione al Pentagono", lang: "it", copy_group: "6", seen: at(8) }),
    make({ id: "7", title: "五角大楼爆炸", copy_group: "7", seen: at(8) }),
    make({ id: "8", title: "五角大楼爆炸", copy_group: "7", seen: at(9) }),
    make({ id: "9", title: "五角大楼爆炸", copy_group: "7", seen: at(9) }),
    make({ id: "10", title: "Lone Pentagon explosion headline", copy_group: "10", seen: at(20) }),
  ]);
  const track = wordingTrack(t, claim, "en");

  it("starts with the claim, then shows the most-used headline of each window", () => {
    expect(track.map((f) => f.text)).toEqual([
      claim, "Fake explosion photo at Pentagon", "Pentagon explosion photo rattles stocks",
    ]);
  });
  it("cites the articles behind each wording and never shows it before its window closes", () => {
    expect(track[1]!.articles.map((a) => a.id)).toEqual(["1", "2"]);
    expect(track[1]!.at).toBe(Date.UTC(2023, 4, 22, 6));
    for (const f of track.slice(1)) for (const a of f.articles) expect(Date.parse(a.seen)).toBeLessThanOrEqual(f.at);
  });
  it("ignores other languages, wrong language labels and headlines used once", () => {
    expect(track.some((f) => /Esplosione|五|Lone/.test(f.text))).toBe(false);
  });
  it("finds the frame for a time", () => {
    expect(frameAt(track, t.start)).toBe(0);
    expect(frameAt(track, track[2]!.at)).toBe(2);
    expect(frameAt(track, track[2]!.at - 1)).toBe(1);
  });
});

describe("trackWords", () => {
  it("keeps the identity of words that survive and marks the new ones", () => {
    const [a, b] = trackWords(["A photo shows an explosion", "Fake photo of an explosion"]) as [Word[], Word[]];
    type Word = { id: number; text: string; isNew: boolean };
    expect(b.map((w) => w.isNew)).toEqual([true, false, true, false, false]);
    expect(b[1]!.id).toBe(a[1]!.id);
    expect(new Set(b.map((w) => w.id)).size).toBe(b.length);
  });
  it("treats a word that only moved as kept", () => {
    const [a, b] = trackWords(["hoax of an explosion", "explosion hoax an an"]);
    expect(b!.map((w) => w.isNew)).toEqual([false, false, false, true]);
    expect(b![0]!.id).toBe(a![3]!.id);
  });
  it("ignores case and punctuation when matching", () => {
    const [, b] = trackWords(["the Pentagon", "The ‘Pentagon’, again"]);
    expect(b!.map((w) => w.isNew)).toEqual([false, false, true]);
  });
});

describe("factCheckMoment", () => {
  const f = (date: string | null) => ({ id: "f", url: "https://x.org/", publisher: "X", date, country: "BR", rating: "Falso", claim: "" });
  it("waits until the dated day is over, because only the day is known", () => {
    const m = factCheckMoment([f("2023-05-24"), f(null), f("2023-05-22")], Date.UTC(2023, 4, 22, 14))!;
    expect(m.from).toBe(Date.UTC(2023, 4, 22, 14));
    expect(m.by).toBe(Date.UTC(2023, 4, 23));
  });
  it("returns nothing without a dated fact-check", () => expect(factCheckMoment([f(null)], 0)).toBeNull());
  it("keeps a whole-day range", () => expect(factCheckMoment([f("2023-05-24")], 0)!.by - factCheckMoment([f("2023-05-24")], 0)!.from).toBe(24 * HOUR));
});
