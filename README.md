# Affiliation Level Check

[Русский](README.ru.md) · [Download the offline tool](https://github.com/Vanargo/affiliation-level-check/releases/download/v1.0.0/affiliation-level-check.html) · [Sample CSV](examples/sample.csv) · [Reproduce the study](docs/reproduce.md)

A librarian preparing a departmental report sees “Biology Department, University of Ghent, Ghent, Belgium”. The verified [ROR](https://ror.org/) ID identifies Ghent University. Counting this paper for a department still requires a closer look. [AffRoDB 1.0, record 127](https://zenodo.org/records/15322098).

This offline research tool estimates whether one **previously verified organization ID** represents the most specific organization named in an affiliation (**Exact**) or a parent (**Parent**). It cannot verify the ID, supply a missing department or automatically assign papers to units. The categories follow [Kallipoliti et al., Table 1](https://arxiv.org/pdf/2505.07577#page=9).

## Try it

1. Download the [single HTML file](https://github.com/Vanargo/affiliation-level-check/releases/download/v1.0.0/affiliation-level-check.html) and open it locally in Chrome. No server, account or installation needed. The source template `page.html` requires a build.
2. Select **Open example** to compare predictions with expert labels from [AffRoDB, records 38 and 127](https://zenodo.org/records/15322098). Both records were used in development.
3. Choose a UTF-8 CSV with the header `record_id,affiliation,ror_id` as in the [sample](examples/sample.csv). Use unique record IDs and one full ROR URL per row. Limits are 5 MiB, 10,000 rows and 4,096 Unicode characters per field.
4. Select **Needs review** and expand individual decisions. Check all consequential decisions manually. The filter has not been validated as an error detector.
5. Save a full JSON report containing your input or a [CSV with row numbers](examples/review.csv). Clear removes the page's working data. Downloaded reports remain on disk.

![Two example affiliations in the English version](docs/preview.png)

## What the experiment found

On 366 held-out records, M1 agreed with the expert labels in **345 cases (94.26%)**. It called 17 parent links exact and four exact links parent. Of its 102 exact predictions, 85 were correct. A departmental list still needs review.

The [predefined primary measure](docs/experiment-protocol.md) gives equal weight to identifying each category. M1 scored **94.68%** versus **89.31%** for the strongest of three simple rules. The gain was **5.37 percentage points**, with a 95% resampling interval of **2.64 to 7.87** across linked groups. The lower endpoint falls below the three-point target. The study cannot establish that the gain is at least three points.

![Balanced accuracy for six methods](results/comparison.svg)

[Report in Russian](docs/report.md) · [Row-level results](results/paired.csv) · [All scores](results/metrics.json) · [Test record and commands](docs/reproduce.md)

The experiment used records with one final ID from [AffRoDB 1.0](https://zenodo.org/records/15322098) and names from [ROR 1.40, January 2024](https://zenodo.org/records/10482057). It does not measure performance on new registry versions, incorrect IDs, arbitrary languages or a live library workflow. The clean repeat was internal.

## Project files

[Study plan](docs/project-plan.md) · [Related work](docs/evidence-review.md) · [Data audit](docs/data.md) · [Fixed split](docs/split.csv) · [Methods](docs/methodology.md) · [Design](docs/architecture.md) · [Test plan](docs/verification-plan.md)

Code is licensed under [MIT](LICENSE). The [AffRoDB release](https://zenodo.org/records/15322098) and [ROR data](https://ror.readme.io/docs/data-dump) are CC0. The HTML embeds ROR names, learned parameters, character fragments and two examples. The original archives are distributed by their providers.
