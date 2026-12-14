# Affiliation Level Check

[Русский](README.ru.md) · [Data audit](docs/data.md) · [Evaluation protocol](docs/experiment-protocol.md) · [Fixed split](docs/split.csv)

A university ID can be correct while leaving a department unidentified. Given an affiliation from a paper and one **already verified** Research Organization Registry (ROR) ID, can a model tell which level that ID represents?

**Design stage · 14 December 2026.** The source files and the evaluation split have been checked. The classifier, browser tool and performance results are pending.

## What the distinction looks like

These are source annotations from the development set. The registry name may differ from the wording in the paper.

| Affiliation as printed | ROR name | Expert label |
|---|---|---|
| 4Univ Autònoma de Barcelona, Cerdanyola del Vallès, Spain | Autonomous University of Barcelona | Exact |
| Biology Department, University of Ghent, Ghent, Belgium | Ghent University | Ancestor |

Sources: [AffRoDB 1.0](https://zenodo.org/records/15322098), lines 38 and 127, joined to [ROR 1.40](https://zenodo.org/records/10482057) by ID. The initial “4” occurs in the source.

## What a research librarian could do

Open an offline page, select a table of previously linked affiliations and inspect the records that may have lost detail. The planned report will preserve the original text, registry name, predicted level and reasons for review. An ancestor link may be sufficient for university counts. A departmental report needs more information. The tool will neither identify the missing department nor validate the supplied link.

## How to check the claim

Of 1,374 source rows, 1,285 have a single final ID. We reserved 366 for evaluation, keeping shared organizations, publications and normalized strings together. The main comparison will give equal weight to correct recognition of each level. It will compare a text model using the registry name against a constant answer, a vocabulary rule and a name comparison. The protocol also tests what the registry name adds beyond the text alone.

The [data audit](docs/data.md) lists file hashes, counts and split reconstruction steps. The [test plan](docs/verification-plan.md) separates reproducing scores from trying the tool. A third party has yet to reproduce any project result.

## Design documents

The technical documents are in Russian. [Scope and milestones](docs/project-plan.md) · [Related work](docs/evidence-review.md) · [Models](docs/methodology.md) · [Local processing](docs/architecture.md).

Source data are available under CC0 from [AffRoDB](https://zenodo.org/records/15322098) and [ROR](https://ror.readme.io/docs/data-dump). The split is derived from these releases. The original archives are distributed by their providers.
