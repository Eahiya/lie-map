import { AnimatePresence, motion } from "motion/react";
import type { Word } from "@/lib/wording";

const move = { duration: 0.55, ease: [0.3, 0, 0.15, 1] as const };

/** The words themselves show the change: survivors travel to their new place, new words arrive underlined. */
export function ClaimWords({ text, words, lang, still }: { text: string; words: Word[]; lang: string; still: boolean }) {
  const size = text.length > 75 ? "text-[1.55rem] md:text-[1.8rem] lg:text-[2.1rem]" : "text-[1.8rem] lg:text-[2.6rem]";
  const changed = words.some((w) => w.isNew);
  return (
    <div lang={lang} className={`min-h-[7.4rem] font-serif leading-[1.12] md:min-h-[4.6rem] lg:min-h-0 ${size}`}>
      <p className="sr-only" data-testid="wording">{text}</p>
      <div aria-hidden="true" className="relative flex flex-wrap gap-x-[0.24em]">
        <AnimatePresence mode="popLayout" initial={false}>
          {words.map((w) => (
            <motion.span
              key={w.id}
              layout={!still}
              className={
                w.isNew ? "font-semibold underline decoration-1 underline-offset-[0.14em]" : changed ? "text-muted" : "text-paper"
              }
              initial={still ? false : { opacity: 0, y: "0.4em" }}
              animate={{ opacity: 1, y: 0 }}
              exit={still ? { opacity: 0, transition: { duration: 0 } } : { opacity: 0, y: "-0.5em", transition: { duration: 0.4 } }}
              transition={move}
            >
              {w.text}
            </motion.span>
          ))}
        </AnimatePresence>
      </div>
    </div>
  );
}
