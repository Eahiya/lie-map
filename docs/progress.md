# Progress

## Phase 0: source test - done, approved
Go for 5G and the Pentagon image. Partial for the Rs 2000 note. Details in `source-tests.md`.

## Phase 1: vertical slice - done, approved
A map with play, pause, speed and scrubbing, driven by a versioned case file.

## Phase 2: analysis - done, approved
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

## Phase 3: hero map screen - done, awaiting approval
The map fills the screen. Each article is one mark, shaped and coloured by stance, and opens its source, reason, confidence
and link. The claim's words move and change with the timeline. Arcs appear only with evidence; possible ones are dashed and
off by default. The first dated fact-check sends one ring. Reduced motion replaces playback with day steps.

Checked at 375, 768 and 1440 px, with a keyboard, with reduced motion, with 3 sources, with a failed file and without WebGL.

Weak points:
- The changing text shows only headlines labelled English, and only one used at least twice in a six-hour window.
- Those headlines describe coverage. For this case most of them debunk the claim, so nearly every mark is cyan.
- Crowded clusters move at most 4 degrees from their country and may overlap in Europe on small screens. Zoom in to separate them.
- On a phone, single marks are too small to tap reliably. The source list covers the same articles.
- Not yet tested on a real phone or in Safari or Firefox.
- The landing page, mutation tree, evidence table and gallery come in later phases.

Open:
- 41 headlines in `case-files/pentagon/review.csv` need a decision.
- GDELT and Data Commons terms are still unread, because their sites are blocked here.
- `publisher-countries.csv` needs human review.
- Laptop details, Google API key, Case File choices.
