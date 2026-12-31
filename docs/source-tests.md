# Phase 0: source tests

Run on 31 December 2026 from a cloud machine. **Decision: go, with one change of plan** (see the end).

## Sources

| Source | Access | Limits seen | Coverage found | Verdict |
|---|---|---|---|---|
| GDELT Article List (GAL) | Open files on Google Cloud Storage, no key | None hit at 128 parallel requests | Files found from Jan 2020 to Dec 2026, none in the 2019 dates tried. Headlines, language, URL | **Main news source, 2020 onwards** |
| GDELT GKG v1 daily | Same | None hit | Tried 2013 to 2023. URLs only, no headlines | Main news source before 2020 |
| GDELT GKG v2, 15-minute | Same | None hit | Headlines absent in every file tried up to 1 Sep 2019, present by 1 Dec 2019. Has links and some publication times | Link evidence in Phase 2 |
| GDELT DOC search API | Open, no key | Every valid query returned 429 or a dropped connection, even spaced 10 s apart | **Not established** | Do not depend on it. Retry from the laptop |
| Data Commons ClaimReview feed | Open file, no key, 293 MB | None | 229,137 records, 100,399 with a claim. Many publishers, gaps likely | **Main fact-check source** |
| Google Fact Check Tools API | Needs a free key | Not tested | Not tested | Optional. Test when a key exists |
| Wikipedia API | Open | Two calls worked, then 429 (shared address) | Not tested in depth | Background only. Retry from the laptop |
| Internet Archive | Blocked on this machine | - | Not tested | Try from the laptop to confirm dates |

All cost nothing. **Terms are not verified**: the GDELT and Data Commons terms pages were not reachable or
not checked here. They must be read and recorded before anything is published.

Sample rows: `tests/fixtures/gal_rows_sample.json` and `docs/phase0-samples/`.

## Results for three hoaxes

| | 5G and COVID-19 | Pentagon image | Rs 2000 note chip |
|---|---|---|---|
| Window | 20 Jan to 14 Apr 2020 | 22 to 25 May 2023 | 8 to 30 Nov 2016 |
| Rows scanned | 80,608,025 | 2,806,538 | 5,237,506 |
| Downloaded | 8.07 GB | 0.75 GB | 1.43 GB |
| Unique URLs matched | 4,584 | 999 | 85 |
| Relevant in a random 50 | 31 (95% CI 48-74%) | 49 (90-100%) | 39 (65-87%) |
| Countries in all matches | 110 | 69 | 5 |
| Fact-checks found, dated | 46 (55 in total) | 6 | 2, from 2019 and 2024 |
| Decision | **Go** | **Go** | **Partial**: one country, no headlines |

Relevance was judged by Claude from headlines or URLs alone. It is a provisional check, not the hand-labelled
evaluation set of Phase 4. Country and fact-check counts include some irrelevant matches. The windows were chosen
in advance, so nothing outside them was searched.

## What we learned

1. **News rarely repeats a hoax.** In the samples, the headline or URL appears to repeat the claim in 1 of 50 (5G),
   0 of 50 (Pentagon) and 3 of 50 (note). Most items report or debunk it. The map will mostly show *coverage* of a hoax.
2. **GAL's `date` is not always when GDELT saw the page.** In 2023 it can be the publisher's own time: one article about
   the May event is dated January, and one appears about three hours before the story because of a time zone error. We use
   the archive file's time as `seen` and store the publisher's date separately.
3. **`seen` is close to publication.** For 5G, 1,229 of 1,248 URLs containing a date were seen within one day of it.
   For the Pentagon, 931 of 1,017 rows were seen within six hours of the publisher's date.
4. **Publisher country is imperfect.** The table is from May 2018. Clear errors in the samples: Courrier International
   listed as United States, SpaceWar as Iraq. Newer sites are missing. A reviewed corrections file is needed.
5. **Copies are common.** 999 Pentagon URLs share 535 distinct headlines.
6. **Undated reviews are mostly junk.** Of 132,340 records with no date, about 10,600 contain a claim.

## Change of plan

- Use GDELT's bulk files, not its search API.
- Prefer hoaxes from **2020 onwards**. Earlier ones have no headlines here, so wording changes would need manual import.
- Live Investigation cannot scan months of files on demand (about 95 to 190 MB per day of news). It should search a
  short window, or use the search API if it works from the laptop. Decide in Phase 6.
