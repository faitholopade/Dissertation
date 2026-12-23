# Reviewing follow-up evidence

A case can have several sources. A report might correct an earlier account, document a remedy or identify a new group of people affected. This tool keeps those documents available for a reviewer to compare. It never adds search results to the graph or changes corpus labels.

## Try it offline

From the repository root, using Python 3.12 or later, run the following command.

```bash
python src/discover_evidence.py --replay examples/evidence.json --out .evidence/demo
```

The [example](../examples/evidence.json) contains three hand-picked public links. The order illustrates how the tool works. It makes no claim about Exa's rankings. Open `.evidence/demo/review.csv` and look at the three rows.

| Source | What to check |
| --- | --- |
| [Royal Commission report](https://robodebt.royalcommission.gov.au/publications/report) | The word “Robodebt” points to two existing records. Compare the report with each one and note any new findings. |
| Robodebt entry in AIAAIC | Its URL and title already appear in the corpus under `AIAAIC0107`. Check whether the source has changed since collection. |
| [EEOC hiring settlement](https://www.eeoc.gov/newsroom/itutorgroup-pay-365000-settle-eeoc-discriminatory-hiring-suit) | The word “discriminatory” also appears in an unrelated case about a marriage investigation. Discard that suggested link and assess the hiring source on its own merits. |

## Run a live search

Set `EXA_API_KEY` in your shell environment. Keep it out of the repository. This example sends two [Exa Search](https://exa.ai/docs/reference/search) requests, asking for up to five results each. Live requests can incur charges.

```bash
python src/discover_evidence.py --live --scenario A --scenario B --since 2026-01-01 --limit 5 --out .evidence/pilot
```

Each scenario corresponds to a question in [Step 08](../src/08_fria_demo_scenarios.py). The [search queries](../src/discover_evidence.py) are fixed public descriptions. The tool does not send your corpus or review notes.

| ID | Search topic |
| --- | --- |
| A | Welfare eligibility and debt recovery |
| B | Bias in recruitment and shortlisting |
| C | Surveillance in public housing |
| D | Errors in AI assistance for benefits case workers |
| E | Discrimination in profiling and risk scoring |

Omit `--scenario` to run all five queries once. The result limit per query defaults to 10 and accepts 1–10. The optional `--since` filter uses midnight UTC on the publication date, which can differ from the incident date. A date filter can miss undated documents.

## Make a review decision

1. Open the source and verify the date, organisation, system, affected group and outcome. Check the [selection criteria](selection_criteria.md) and distinguish allegations from findings.
2. Compare the source with the suggested records in [the corpus](../data/master_annotation_table_v05.csv). A blank match column does not establish that a case is new.
3. Replace `pending` in `decision` with `new case`, `follow-up`, `duplicate`, `out of scope` or `unclear`. Record any relevant source IDs in `related_record`. In `notes`, give a page or section and a short reason for your decision.
4. Keep the reviewed CSV alongside its snapshot. Compare decisions independently before proposing a corpus change. Nothing in this workflow updates the original study.

### How matching works

- `hits` preserves the scenario and rank of each appearance. For example, `A#2, E#1` means the same URL ranked second for A and first for E. URL comparisons ignore fragments and common tracking parameters. Different URLs stay separate even if their titles match.
- `corpus_matches` lists records with a matching URL in their descriptions or the same title after normalising case and whitespace. Some records lack URLs. An exact title can also occur on unrelated pages.
- When there is no exact match, `title_clues` shows shared words of at least eight letters found in up to three distinct corpus titles. These are prompts for human review. They can miss acronyms, different spellings and translations.

## Repeat a review

Each run needs a fresh output directory to protect previous decisions. The existing Git ignore rules cover `.evidence/`. Live snapshots retain the queries, search settings, retrieval times, request IDs and ordered result metadata. They omit API credentials and page bodies. Replaying a snapshot against the same corpus and code reproduces the initial sheet even if rankings change. The linked pages themselves may change.

```bash
python src/discover_evidence.py --replay .evidence/pilot/snapshot.json --out .evidence/second-review
python -m unittest discover -s tests -v
```

The tests use a simulated HTTP response and the local corpus. They require no credentials or network access.
