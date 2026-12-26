# Medicare Healthcare Analytics & Data Quality Platform

[Yuqi Han](https://github.com/Yuqi-Han) · **09 / Public data** · Public CMS aggregates · [Read-only demo](https://yuqi-han.github.io/cms-medicare-healthcare-analytics/)

**Medicare Atlas V2** · [Executive brief and three cases](BRIEF.md) · [Tableau preview](docs/Medicare.twbx) · [Power BI project](docs/Medicare-PowerBI.zip) · [Release manifest](docs/release_manifest.json)

Start with **Rating exposure**. Facilities with stars account for 86.86% of hospitals but 98.69% of discharges. Compare smaller hospitals before using a rated-only sample. Then inspect **Service mix** and **Age sensitivity** for Connecticut. Desktop previews require local validation.

[Open Medicare Atlas](https://yuqi-han.github.io/cms-medicare-healthcare-analytics/) · [Excel workbook](https://yuqi-han.github.io/cms-medicare-healthcare-analytics/medicare.xlsx) · [Methods and sources](METHODS.md) · [Run locally](RUNBOOK.md) · [BI guide](BI.md)

**How much of Connecticut’s spending gap remains after standardization?** In 2024, actual payment per Original Medicare beneficiary exceeded the published national figure by **$1,981.18**. The difference was **$453.09** using standardized payments. Connecticut moved from fourth to twelfth among the 50 states and DC. Neither rank establishes efficiency or quality.

## Dashboard walkthrough

Compare **Spending gaps** with **Rating exposure**. A rating covers a facility. Weighting by discharges answers a different question about patient volume.

[![Medicare walkthrough, with numbered steps and captions](https://raw.githubusercontent.com/Yuqi-Han/Yuqi-Han/main/assets/p9.gif)](https://yuqi-han.github.io/cms-medicare-healthcare-analytics/)

<details>
<summary>Static preview</summary>

![Connecticut spending, emergency visits and readmissions compared with national figures](overview.png)

</details>

### Decision flow

```mermaid
flowchart TD
    A["CMS spending files"] --> C["Align year and population"]
    B["National benchmark"] --> C
    C --> D["Compare payment gaps"]
    D --> E["Actual payments"]
    D --> F["Standardized payments"]
```


## A three-minute review

1. **Compare states** — Switch the benchmark from the US to a New England neighbor. Hold the year and age band fixed. [Annual figures](docs/bi.csv) follow beneficiary residence.
2. **Service mix** — Connecticut’s 2024 standardized outpatient payment was $453.74 above the US per beneficiary. The inpatient gap was $328.90. Other categories offset some of those differences. The selected services are not an exhaustive accounting bridge.
3. **Boundary change** — Connecticut moved from eight county rows in 2021 to nine named planning regions in 2022. Keep the two sets separate. Use [population sensitivity](docs/sensitivity.csv) to see how small-area inclusion changes an unweighted median.
4. **Payment lab** — Connecticut’s 25 inpatient facilities reported 74,575 discharges and $1,311,976,083 in Medicare payments. Dividing the totals gives $17,592.71 per discharge. Giving each hospital equal weight answers a different question.
5. **Linkage audit** — Of 3,044 inpatient facilities, 2,644 had an overall star rating in the later directory, 322 matched without a rating and 78 did not match. [Inspect the exceptions](docs/unlinked.csv) before comparing coverage.

## Release checks

Python selects a minimal public extract from three pinned CMS sources. SQLite and R independently check state totals. DuckDB reads back Parquet, PostgreSQL repeats the rollup in a temporary table, and browser tests exercise 42 views and the downloads. Only the static reports are published on Pages. The optional API is local and read-only.

[Source contract](sources.json) · [SQL](sql) · [Release controls](docs/checks.csv) · [Regression fixtures](docs/probes.csv) · [Workflow](https://github.com/Yuqi-Han/cms-medicare-healthcare-analytics/actions)

Independent portfolio project by **Yuqi Han**. Public CMS aggregates and facility data only. No patient records, employer materials or CMS endorsement. The injected validation errors are test fixtures. The findings are descriptive and cannot support clinical decisions or hospital recommendations.

## Reproduce the evidence

Pinned CMS projection → Python field validation → SQLite dimensional views → independent R checks → Excel, desktop previews and static browser views. CI also compares provider totals in DuckDB and PostgreSQL before Pages deployment.

- [Analytical SQL](sql/atlas.sql) covers state benchmarks, moving means, growth, age weights, provider denominators and spending changes.
- [Field-level suppression](docs/missingness.csv) and the [KPI catalog](docs/catalog.csv) explain what enters the reports.
- [Review queue](docs/actions.csv) records unresolved limitations, closure tests and role assignments.
- [Release checks](assurance.py) compare the pinned source with derived outputs. A passing build can still contain disclosed missing ratings and unmatched facilities.

---

**Related studies** · [Claims analytics](https://github.com/Yuqi-Han/healthcare-claims-analytics) · [Responsible AI](https://github.com/Yuqi-Han/healthcare-responsible-ai-analytics) · [FHIR intake](https://github.com/Yuqi-Han/fhir-prior-authorization)

[Back to Yuqi Han’s portfolio](https://github.com/Yuqi-Han)
