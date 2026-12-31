# Model card: headline stance and relevance

## What it does
Given a claim and a news headline, it suggests whether the headline is about the claim and whether it
`reports-neutrally`, `questions-or-debunks`, is `unrelated`, or is `unclear`. It never outputs `repeats`. Headlines that
may repeat a claim are flagged for a person.

It does not judge whether a claim is true, and must not be used to rate publishers or people.

## Parts
| Part | Licence | Use |
|---|---|---|
| Word list in `packages/analysis/cues.py` | this project | Words such as "hoax" in the main languages collected |
| `MoritzLaurer/mDeBERTa-v3-base-mnli-xnli` | MIT | Does the headline support or contradict the claim? |
| `intfloat/multilingual-e5-small` | MIT | How close is the headline to the claim? |

Neither model was trained further. Only the thresholds were chosen, on the development labels.

## Test scores
Four claims that the rules had never seen, labelled by a person. Split by claim, so no hoax is in both sets.

<!-- scores:start -->
**Not measured yet.** 0 of 240 headlines are labelled. Scores need at least 200.
<!-- scores:end -->

## Development check, not an accuracy claim
Labelled by Claude, who had read many of the headlines before writing the word list.

| Claim | Stance macro F1 | Majority baseline | Relevance F1 | Keyword baseline | n |
|---|---|---|---|---|---|
| Pentagon explosion | 0.61 | 0.21 | 0.98 | 0.97 | 119 |
| 5G and coronavirus | 0.55 | 0.17 | 0.92 | 0.77 | 50 |
| Rs 2000 note chip | 0.49 | 0.20 | 0.95 | 0.88 | 50 |

## Known failures
- The model was right in 3 of 12 cases when allowed to say `repeats`, so it no longer can.
- Only headlines are read. A debunk under a neutral headline is missed.
- A debunk word can refer to something else in the headline.
- Languages missing from the word list depend on the model alone.
- The word list was written for the development claims and may suit image hoaxes best.

## Limits of the test
- One person labels, so agreement between people is unknown.
- Most headlines are not in English, and the person may rely on Claude's translations.
- Only headlines that matched the keywords are sampled. What the keywords missed is not measured.
- Four claims are few. Expect different results on others.
