# Development labels

Labelled by Claude from the headline (or, for `note2000`, the URL) before any model was run. They exist to build and
check Phase 2. They are **not** the hand-labelled evaluation set of Phase 4 and no accuracy claim may be based on them.

- `repeats`: presents the claim as true, with no doubt and no attribution
- `reports-neutrally`: about the claim, attributed or asked as an open question, without a verdict
- `questions-or-debunks`: says or implies the claim is false, unconfirmed or a conspiracy theory
- `unrelated`: about something else

Samples: `random` is a random draw of matched articles. `no-cue` holds Pentagon headlines without obvious words like
"fake", chosen because they are harder. Its scores must not be read as typical.
