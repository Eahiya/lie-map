# Decisions

| Phase | Decision | Why |
|---|---|---|
| 0 | GDELT bulk files, not its search API | The API refused every valid query in testing |
| 0 | "Seen" is the archive file's time | The publisher's own date can be wrong |
| 1 | The Pydantic model is the source of the schema; JSON Schema and TypeScript are generated | One definition, no drift. A test checks the JSON Schema is current |
| 1 | One circle per publisher country, sized by article count | We know the country, not the city. Scattered dots would suggest precision we do not have |
| 1 | Each country pulses once, on its first article | The brief asks for no endless blinking |
| 1 | One neutral colour for every circle | Stance is not classified until Phase 2, and colour must carry meaning |
| 1 | The map draws land only, no borders | Avoids taking a side on disputed borders. Revisit in Phase 3 |
| 1 | A publisher with an unclear country is left off the map and counted | A wrong point is worse than a missing one |
| 1 | No `apps/api` yet | Nothing needs a server until Live Investigation in Phase 6 |
| 2 | Stance comes from a visible word list plus a language model, not a model alone | The small model first tried was close to guessing. The list caught 25 of 25 debunks for 5G |
| 2 | mDeBERTa-v3-base (MIT) replaces the smaller MiniLM model for inference | Clearly better on our labels, about 1 minute for 1,000 headlines on 4 processor cores |
| 2 | Rules never output `repeats`. Those headlines wait for a person | When allowed to, the model was right in 3 of 12 cases |
| 2 | Contradiction from the model alone gives `unclear` | It also fires on unrelated business news |
| 2 | Each language's average is removed before grouping wordings | Without this the groups were simply languages |
| 2 | Truth lag is a range | Fact-checks are dated only to the day |
| 2 | Personal names in GDELT's author field are dropped on reading | Only known news agencies are kept |
| 3 | One mark per article, packed outward from the publisher's country in the order seen | Every point can open its source, and a cluster visibly grows. Replaces one circle per country |
| 3 | The changing text is the most-used real headline of each six hours, shown once that window closes | No invented wording, and words never appear before their articles |
| 3 | The fact-check ring fires at the end of its day (UTC) | Only the day is known, so an earlier time would be a guess |
| 3 | Confidence is shown as strong, medium or weak | The rule scores are not measured accuracy, so a percentage would mislead |
| 3 | Antarctica removed from the land file | No publishers there, and it wasted space on phones |
| 3 | Schema 1.2 adds the claim's language and each fact-checker's country | Needed for the wording track and the ring |
| 4 | The test uses four new claims, not the Case Files | The rules were written after reading headlines from the first three, so scoring on those would flatter them |
| 4 | Plain random sample, 60 distinct headlines per claim | Easy to explain, and no claim outweighs another |
| 4 | The labelling page never shows what the rules said | Seeing it would pull the labels towards it |
| 4 | "Can't tell" is allowed and left out of the scores, with its count shown | Forcing a guess would add noise |
| 4 | An `unclear` from the rules counts as a miss | Otherwise saying `unclear` more often would raise the score |
