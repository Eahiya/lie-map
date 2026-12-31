# The Lie Map

See when a debunked claim appeared in public news sources around the world. Early development.

The included case is a **demo and has not been reviewed**. Labels come from rules that read only
headlines, and some headlines still need a person to decide. Headlines belong to their publishers.

## See the demo

Needs Git and Node.js 22+.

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

Open http://localhost:3000 and press Play. The case file is already included.

## Rebuild the data

Needs Python 3.12+ and [uv](https://docs.astral.sh/uv/). Downloads about 9 GB in total, most of it scanned and not kept, plus the
Python libraries and two language models (about 1.5 GB). Run from this folder:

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

## Measure accuracy

Label the test headlines in your browser. Each key press is saved:

```bash
uv run python -m packages.evaluation.label
```

After at least 200 labels, score the rules. This updates the Methods page and the model card:

```bash
uv run --extra nlp python -m packages.evaluation.evaluate
```

## Test

```bash
uv run pytest
```

In `apps/web`:

```bash
npm test
```

Repeat the development check of the headline rules:

```bash
uv run --extra nlp python -m packages.evaluation.dev_check
```

After changing `packages/analysis/schema.py`, run `uv run python -m packages.analysis.schema`, then `npm run types`
in `apps/web`.

Docs: [model card](docs/model-card.md), [public datasets](docs/public-datasets.md), [source tests](docs/source-tests.md), [decisions](docs/decisions.md), [progress](docs/progress.md).
