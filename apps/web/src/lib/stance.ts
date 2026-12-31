import type { Article } from "./investigation";

export type Stance = Article["stance"];
export type Rgb = [number, number, number];

/** Colour always comes with a shape and a word, so it never carries the meaning alone. */
export const STANCES: Record<Stance, { label: string; symbol: string; text: string; rgb: Rgb }> = {
  repeats: { label: "Repeats", symbol: "▲", text: "text-repeats", rgb: [242, 169, 59] },
  "reports-neutrally": { label: "Reports neutrally", symbol: "●", text: "text-neutral", rgb: [169, 180, 190] },
  "questions-or-debunks": { label: "Questions or debunks", symbol: "◆", text: "text-debunks", rgb: [98, 203, 226] },
  unclear: { label: "Unclear", symbol: "○", text: "text-paper", rgb: [243, 238, 227] },
  unrelated: { label: "Unrelated", symbol: "×", text: "text-muted", rgb: [179, 192, 204] },
};
export const SHOWN: Stance[] = ["repeats", "reports-neutrally", "questions-or-debunks", "unclear"];
export const PAPER: Rgb = [243, 238, 227];

export const strength = (a: Article) =>
  a.decided_by === "person" ? "Decided by a person" : a.confidence >= 0.9 ? "Strong rule match" : a.confidence >= 0.7 ? "Medium rule match" : "Weak rule match";

/** "word: fake" in the data becomes a sentence for readers. */
export const reason = (a: Article) =>
  a.basis.startsWith("word: ") ? `The headline says “${a.basis.slice(6).replace(/,$/, "")}”.` : `${a.basis.charAt(0).toUpperCase()}${a.basis.slice(1)}.`;
