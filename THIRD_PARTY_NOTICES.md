# Third-party notices

The [MIT licence](LICENSE) covers this project's own code. Everything below stays under its owner's terms.
Licences were checked on 31 December 2026.

## Content and data in this repository

| What | Where | Owner and terms |
|---|---|---|
| Headlines and links | `case-files/`, `packages/evaluation/`, screenshots | Each publisher. Kept short, with a link to the source. Not covered by MIT |
| Article records | `case-files/`, `packages/evaluation/` | [The GDELT Project](https://www.gdeltproject.org/). Free for any use with credit and a link |
| Fact-check claims and ratings | `case-files/` | The named fact-checkers, through the [Data Commons fact-check feed](https://datacommons.org/factcheck/download), offered under CC BY. A record can set its own terms |
| Map shapes | `apps/web/public/map/land.json` | [Natural Earth](https://www.naturalearthdata.com/), public domain |

The GDELT and Data Commons terms were read through search summaries, because both sites are blocked on the machine this
was built on. Open the links and confirm them before relying on this table.

## Downloaded when you build or run it

| What | Licence |
|---|---|
| [multilingual-e5-small](https://huggingface.co/intfloat/multilingual-e5-small) model | MIT |
| [mDeBERTa-v3-base-mnli-xnli](https://huggingface.co/MoritzLaurer/mDeBERTa-v3-base-mnli-xnli) model | MIT |
| Newsreader, Public Sans and IBM Plex Mono fonts | SIL Open Font License 1.1 |
| Next.js, React, Motion, deck.gl, Tailwind CSS | MIT |
| MapLibre GL JS | BSD 3-Clause |
| TypeScript, sentence-transformers, Transformers | Apache 2.0 |
| scikit-learn | BSD 3-Clause |
| PyTorch | BSD 3-Clause and others |
| Pydantic, pytest, Ruff | MIT |

Every other package is listed in `apps/web/package-lock.json`, with its licence, and in `uv.lock`.
Worth knowing:

- `sharp`, an optional part of Next.js, uses the LGPL library libvips. The built site does not contain it.
- On Linux, PyTorch also downloads NVIDIA libraries under NVIDIA's own licence. This project does not need or share them.
- `lightningcss` and `axe-core` (MPL 2.0) are build and checking tools, and are not in the built site.

If something here is wrong or you own content and want it removed,
[open an issue](https://github.com/Eahiya/lie-map/issues/new).
