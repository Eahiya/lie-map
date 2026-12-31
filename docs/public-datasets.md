# Public datasets, checked 31 December 2026

None is used yet. Licences are as shown on each dataset's page, and need checking again before use.

| Dataset | What it holds | Licence shown | Verdict |
|---|---|---|---|
| [ans-stance](https://huggingface.co/datasets/strombergnlp/ans-stance) | Pairs of Arabic news titles: agree, disagree, other | Apache 2.0 | **Best fit.** Headline against headline, as we do. Arabic only |
| [AraStance](https://huggingface.co/datasets/strombergnlp/ara-stance) | Arabic claims with full articles: agree, disagree, discuss, unrelated | CC BY 4.0 | Usable. Its labels are close to ours, but it uses full articles |
| [X-Fact](https://huggingface.co/datasets/utahnlp/x-fact) | Multilingual fact-checked claims | MIT | Not stance. Could help find fact-checks |
| [FNC-1](https://github.com/FakeNewsChallenge/fnc-1) | 49,972 headline and article pairs in English | None found | Do not use without permission |
| [x-stance](https://huggingface.co/datasets/ZurichNLP/x_stance) | Swiss political comments | CC BY-NC 4.0, though [a copy](https://huggingface.co/datasets/strombergnlp/x-stance) says MIT | Avoid. Conflicting licences, and not news |
| [MultiClaim](https://zenodo.org/records/7737983) | Social posts matched to fact-checks in many languages | On request, research only, no sharing | Avoid. Its terms do not suit a public project |
| [MultiClaim, augmented](https://huggingface.co/datasets/MultiMind-SemEval2025/Augmented_MultiClaim_FactCheck_Retrieval) | The same posts rewritten by GPT-4o | MIT | Avoid. The source it comes from is restricted |

"Agree" in these sets is close to our `repeats`, "disagree" to `questions-or-debunks` and "discuss" to
`reports-neutrally`, but they were labelled under different rules. Scores on them could not replace our own test.

MultiClaim's terms were read through a search summary, because zenodo.org is blocked here.
