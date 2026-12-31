# The Lie Map

See when a debunked claim appeared in public news sources around the world. Early development.

## See the demo

Needs Node.js 22+. From this folder:

```bash
cd apps/web
```

```bash
npm install
```

```bash
npm run dev
```

Open http://localhost:3000 and press Play. The case file is already included.

## Rebuild the data

Needs Python 3.12+ and [uv](https://docs.astral.sh/uv/). Downloads about 1 GB in total. Run from this folder:

```bash
uv run python -m scripts.fetch_reference
```

```bash
uv run python -m packages.sources.gdelt pentagon
```

```bash
uv run python -m packages.analysis.build_case pentagon
```

## Test

```bash
uv run pytest
```

In `apps/web`:

```bash
npm test
```

After changing `packages/analysis/schema.py`, run `uv run python -m packages.analysis.schema`, then `npm run types`
in `apps/web`.

Docs: [source tests](docs/source-tests.md), [decisions](docs/decisions.md), [progress](docs/progress.md).
