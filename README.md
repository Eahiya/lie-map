<p align="center">
  <img src="docs/images/banner.png" alt="The Lie Map. Replay how a viral claim moved through the world's news." width="100%">
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/licence-MIT-1d3a56" alt="Licence: MIT"></a>
  <img src="https://img.shields.io/badge/Python-3.12%2B-1d3a56" alt="Python 3.12 or later">
  <img src="https://img.shields.io/badge/Next.js-16-1d3a56" alt="Next.js 16">
  <a href="https://github.com/Eahiya/lie-map/actions/workflows/tests.yml"><img src="https://github.com/Eahiya/lie-map/actions/workflows/tests.yml/badge.svg" alt="Test status"></a>
</p>

<p align="center">
  <a href="#quick-start">Run it</a>, read <a href="docs/model-card.md">the model card</a>
  or see <a href="docs/progress.md">what is done so far</a>.
</p>

> [!IMPORTANT]
> **In development.** It has one case, a demo that no person has reviewed yet. There is no accuracy figure yet either,
> because the test headlines are still being labelled by hand.

![The Pentagon demo case playing: marks appear on a world map as articles are seen, while the headline text changes](docs/images/demo.gif)

## What it does

When a false claim goes viral, it is hard to see how the news handled it. The Lie Map collects news headlines about one claim, in many
languages, and replays them on a world map in the order they were seen. It shows how the wording changed, which publishers
questioned the claim, and when named fact-checkers answered. It never decides what is true.

## Key features

- **Press play and watch it spread.** Each mark is one real article, and opens its source.
- **See who repeated it and who questioned it.** Stance has its own colour and shape.
- **Follow the wording.** Real headlines change on screen, with new words underlined.
- **Trust the arcs.** A solid arc needs a hyperlink or a named news agency. A matching headline is only "possible".
- **Read the fact-checkers' own verdicts**, with links and dates.
- **Know what is missing.** Every case states its sources, dates and gaps.
- **Use it your way.** It works by keyboard, fits phone screens, and respects reduced motion.

## Contents

[Screenshots](#screenshots) |
[How it works](#how-it-works) |
[Architecture](#architecture) |
[Results](#results) |
[Early findings](#early-findings) |
[Quick start](#quick-start) |
[Project structure](#project-structure) |
[Testing](#testing) |
[Limitations and ethics](#limitations-and-ethics) |
[Roadmap](#roadmap) |
[Credits](#data-sources-and-credits) |
[Licence](#licence-and-author)

## Screenshots

<table>
  <tr>
    <td width="50%"><img src="docs/images/map.png" alt="World map with clusters of article marks and arcs between countries"><br>The map, 34 hours into the demo case</td>
    <td width="50%"><img src="docs/images/sources.png" alt="A panel listing each article with its stance, publisher and time"><br>Every mark leads to a source</td>
  </tr>
  <tr>
    <td><img src="docs/images/labelling.png" alt="A page showing one headline with five numbered choices"><br>The labelling page used to test accuracy</td>
    <td align="center"><img src="docs/images/phone.png" alt="The same map on a phone screen" width="46%"><br>On a phone</td>
  </tr>
</table>

## How it works

```mermaid
flowchart TB
  A[Collect headlines] --> B[Keep relevant ones]
  B --> C[Suggest a stance]
  C --> D{May repeat<br/>the claim?}
  D -- yes --> E[A person decides]
  D -- no --> F[Group copies]
  E --> F
  F --> G[Find links and wordings]
  G --> H[Add fact-checks]
  H --> I[Case file]
  I --> J[Map]
```

1. **Collect:** search GDELT's news archive for the claim's keywords in many languages, within set dates.
2. **Keep relevant ones:** two small language models compare each headline with the claim.
3. **Suggest a stance:** check a visible list of words such as "hoax", then a language model. Unsure means `unclear`.
4. **A person decides:** the rules never say an article repeats a claim, because a wrong label would accuse a publisher.
5. **Group copies:** one syndicated story does not count as many independent reports.
6. **Find links and wordings:** each link is stored with its evidence.
7. **Add fact-checks:** ratings stay in the fact-checker's own words.

## Architecture

```mermaid
flowchart TB
  subgraph Sources
    G[GDELT archive]
    C[Data Commons<br/>fact-check feed]
  end
  subgraph Laptop[Your computer, Python]
    S[packages/sources<br/>download and filter] --> K[(data/cache)]
    K --> N[packages/analysis<br/>relevance, stance, links]
    R[review.csv<br/>human decisions] --> N
    L[packages/evaluation<br/>labels and scores]
  end
  subgraph Site[Static site, no server]
    W[apps/web<br/>map, sources, Methods page]
  end
  G --> S
  C --> S
  N --> J[case-files/*.json]
  J --> W
  L --> W
```

| Part | Tool | Why |
|---|---|---|
| Site | Next.js 16 as static files, TypeScript, Tailwind CSS, Motion | Free to host, with no server to run |
| Map | MapLibre GL, deck.gl, Natural Earth | Draws every article smoothly, with no map key or tracking |
| Analysis | Python, Pydantic, scikit-learn | One schema creates both the JSON Schema and the TypeScript types |
| Language models | multilingual-e5-small, mDeBERTa-v3 | Multilingual, open, and small enough for a laptop processor |

It costs nothing to run and needs no paid service or API key. More reasons are in [decisions](docs/decisions.md).

## Results

**Accuracy is not measured yet.** 240 random headlines about four claims the rules had never seen are waiting for hand
labels. Results will go in the [model card](docs/model-card.md), with precision, recall, macro F1, a confusion matrix,
baselines and sample sizes. The scoring script refuses to run on fewer than 200 labels.

<details>
<summary>Results from development, which are not a fair test</summary>

Claude labelled these headlines and had read many of them before writing the word list. They helped choose the method.
They do not show how it does on new claims.

| Claim | Stance macro F1 | Always guessing the most common stance | Relevance F1 | Keywords only | Headlines |
|---|---|---|---|---|---|
| Pentagon explosion | 0.61 | 0.21 | 0.98 | 0.97 | 119 |
| 5G and coronavirus | 0.55 | 0.17 | 0.92 | 0.77 | 50 |
| ₹2000 note chip | 0.49 | 0.20 | 0.95 | 0.88 | 50 |

Source: [phase2-dev-check.json](docs/phase2-dev-check.json)

</details>

## Early findings

All three come from the Pentagon demo case, which no person has reviewed yet.

- **Our record starts late.** We first saw the claim at 14:31 UTC. NBC News reports that RT tweeted it at 14:03.
  We do not collect social media, so we miss at least those 28 minutes.
  ([comparison](case-files/pentagon/timeline-check.json))
- **Much of the coverage was copied.** 764 publishers carried it, but only 387 were the first in our data with a distinct
  headline. ([case file](case-files/pentagon/investigation.json))
- **Most coverage doubted the claim.** The rules labelled 942 of 989 relevant articles as questioning or debunking
  the claim, and none as repeating it, because they are not allowed to. 41 headlines still wait for a person.
  ([review list](case-files/pentagon/review.csv))

## Quick start

You need [Git](https://git-scm.com/downloads) and [Node.js 22 or later](https://nodejs.org/). The commands are the same on
Windows, macOS and Linux.

```bash
git clone https://github.com/Eahiya/lie-map.git
```

```bash
cd lie-map/apps/web
```

```bash
npm install
```

```bash
npm run dev
```

Open http://localhost:3000 and press Play. The demo case is included. The Methods page is at
http://localhost:3000/methods.

No environment variables or API keys are needed.

<details>
<summary>Label headlines and measure accuracy</summary>

Needs [uv](https://docs.astral.sh/uv/getting-started/installation/), which also installs Python. On Windows:

```bash
winget install astral-sh.uv
```

On macOS or Linux:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Run the rest from the `lie-map` folder. Label the test headlines in your browser. Each key press is saved:

```bash
uv run python -m packages.evaluation.label
```

After at least 200 labels, score the rules. This updates the Methods page and the model card, and downloads about 1.5 GB
the first time:

```bash
uv run --extra nlp python -m packages.evaluation.evaluate
```

</details>

<details>
<summary>Rebuild the demo case from the raw data</summary>

Needs uv, as above. It downloads about 9 GB, most of it scanned and not kept, plus about 1.5 GB of Python libraries and
language models. Run these from the `lie-map` folder:

```bash
uv run python -m scripts.fetch_reference
```

```bash
uv run python -m packages.sources.gdelt pentagon
```

```bash
uv run python -m packages.sources.gkg_links pentagon
```

```bash
uv run --extra nlp python -m packages.analysis.build_case pentagon
```

To decide a flagged headline, fill in `decision` and `reviewer` in `case-files/pentagon/review.csv`, then run the last
command again. Decisions are `repeats`, `reports-neutrally`, `questions-or-debunks`, `unrelated` or `unclear`.

</details>

## Project structure

```text
apps/web/             the site
packages/sources/     one downloader per data source
packages/analysis/    relevance, stance, copies, wordings, links
packages/evaluation/  labels, baselines and scores
case-files/           the finished cases, as JSON
docs/                 decisions, progress, model card
scripts/              reference data and README images
tests/                Python tests
```

## Testing

Python tests, from the `lie-map` folder:

```bash
uv run pytest
```

Site tests, from `apps/web`:

```bash
npm test
```

They cover dates, copies, stance thresholds, link evidence, scores, the case file schema, the timeline and the labelling
page. They use saved data and never call a live service. GitHub runs them on every push, along with the type check, the
linters and the site build.

<details>
<summary>For contributors</summary>

After changing `packages/analysis/schema.py`, run `uv run python -m packages.analysis.schema`, then `npm run types` in
`apps/web`. To repeat the development check, run `uv run --extra nlp python -m packages.evaluation.dev_check`. To record
the README images again, see `scripts/readme_images.cjs`.

</details>

## Limitations and ethics

- **"First seen" is not the origin.** It is the earliest page in our sources.
- **Social media and private messages are not included.** Many claims start there.
- **Only headlines are read.** An article can debunk a claim under a neutral headline.
- **A mark shows the publisher's country**, not where its readers were. Some countries may be wrong.
- **Mentioning is not spreading.** Repeating, reporting and debunking are always shown separately.
- **No artificial intelligence decides what is true.** Verdicts come only from named fact-checkers.
- **No profiles of people.** The app shows publishers, not authors or accounts. Headlines can still mention people in the
  news.

Found a wrong label, country, date or link? [Open an issue](https://github.com/Eahiya/lie-map/issues/new) with the
article's address and what should change.

## Roadmap

1. Finish the hand labels and publish the scores, good or bad.
2. Publish 6 to 8 Case Files, each reviewed by a person, with a gallery, evidence table and wording tree.
3. Let people investigate any claim on their own computer.
4. Put the site online, with a short demo video.

## Data sources and credits

- [The GDELT Project](https://www.gdeltproject.org/) for the news archive
- [Data Commons](https://datacommons.org/factcheck/) and the fact-checkers it lists, for ratings
- [Natural Earth](https://www.naturalearthdata.com/) for the map
- [MapLibre](https://maplibre.org/) and [deck.gl](https://deck.gl/) for drawing it

Built with [Claude Code](https://claude.com/claude-code).

## Licence and author

The code is under the [MIT licence](LICENSE). That covers **this project's own code only**. Headlines, snippets, datasets,
models, fonts and map data stay under their owners' terms, listed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

By Eahiya Azad, [@Eahiya on GitHub](https://github.com/Eahiya).
