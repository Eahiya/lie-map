# Progress

## Phase 0: source test - done, approved
Go for 5G and the Pentagon image. Partial for the Rs 2000 note. Details in `source-tests.md`.

## Phase 1: vertical slice - done, approved
A map with play, pause, speed and scrubbing, driven by a versioned case file.

## Phase 2: analysis - done, awaiting approval
Works for the Pentagon case: relevance, stance, near-duplicate groups, wording groups, links with evidence types, measures
and a short sourced story. Each shows in the app. Results of the development check are in `phase2-dev-check.json`.

Weak points:
- The development labels were made by Claude, and the word list was written after reading many of the headlines. Real
  accuracy is unknown until the hand-labelled evaluation in Phase 4.
- Only headlines are read. An article can debunk a claim under a neutral headline.
- An "AI-made image" counts as a debunk word. That suits image hoaxes and may not suit others.
- Wording groups are soft (silhouette about 0.04) and mostly describe coverage of the hoax, not the hoax's own wording.
- Changes of person are not detected. Place is detected only for places listed in the case settings.
- Links were found for the 873 of 999 articles present in GDELT's detailed files.
- Only the Pentagon case has been through the full pipeline. 5G and the Rs 2000 note were used to check the rules.
- In tall, narrow windows the map crops the Americas. Fix in Phase 3.

Open:
- 41 headlines in `case-files/pentagon/review.csv` need a decision.
- GDELT and Data Commons terms are still unread, because their sites are blocked here.
- `publisher-countries.csv` needs human review.
- Laptop details, Google API key, Case File choices.
