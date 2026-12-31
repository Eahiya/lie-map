# Test set

240 headlines, 60 for each of four claims the stance rules had never seen. They test the rules. They are **not** Case
Files and are not shown in the app.

- `pairs.csv`: a plain random sample (seed in `sample.json`) of distinct headlines that matched each claim's keywords in
  GDELT. Copies of the same headline count once.
- `sample.json`: how many headlines each sample came from, and a fingerprint of the rules at that moment.
- `translations.json`: English translations by Claude, to help the person labelling. They can be wrong.
- `labels.csv`: appears when a person starts labelling. Only a person may fill it in.

One name of a private person was removed from an unrelated headline.

Label with `uv run python -m packages.evaluation.label`, then score with
`uv run --extra nlp python -m packages.evaluation.evaluate`. The meaning of each label is in `../dev-labels/README.md`.
