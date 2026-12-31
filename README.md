# The Lie Map

See how a debunked claim appeared in public news sources around the world. Early development.

Setup needs Python 3.12+ and [uv](https://docs.astral.sh/uv/).

```bash
uv run pytest
```

```bash
uv run python -m scripts.phase0.collect pentagon
```

Findings so far: [docs/source-tests.md](docs/source-tests.md).

Before running `scripts.phase0.analyse`, download GDELT's publisher country table:

```bash
curl -o data/cache/domains-by-country-2018.txt https://storage.googleapis.com/data.gdeltproject.org/blog/2018-news-outlets-by-country-may2018-update/MASTER-GDELTDOMAINSBYCOUNTRY-MAY2018.TXT
```
