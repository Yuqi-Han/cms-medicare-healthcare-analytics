# Measurement and release notes

## Source contract

| Public CMS file | Vintage | Unit and selection |
|---|---|---|
| [Geographic Variation](https://data.cms.gov/summary-statistics-on-use-and-payments/medicare-geographic-comparisons/medicare-geographic-variation-by-national-state-county) | 2014–2024 | National and state age cuts, all 2024 county-level rows and historical Connecticut areas |
| [Inpatient Hospitals by Provider](https://data.cms.gov/provider-summary-by-type-of-service/medicare-inpatient-hospitals/medicare-inpatient-hospitals-by-provider) | 2024 | One facility per published CCN in the inpatient prospective payment file |
| [Hospital General Information](https://data.cms.gov/provider-data/dataset/xubh-q36u) | Released November 12, 2026 | Directory fields including overall rating, ownership and emergency services |

The [source manifest](docs/sources.csv) records modification dates, raw row counts, selected rows, original URLs and file hashes. Directory ratings reflect their own measurement periods. They describe availability in a later snapshot, not performance measured in calendar 2024. No live refresh is implied. Address, ZIP, phone and individual records are outside the contract. The public extract retains facility names and identifiers for reproducible linkage.

## Geography

Use the CMS national row directly. The peer distribution includes 50 states and DC. The file also contains PR, VI, Territory and ZZ state codes. They remain outside the peer distribution. National and peer coverage may therefore differ. Local analysis covers the 50 states with county-level records in this extract. Ignore unknown geographic buckets in median comparisons. Do not add the all-age group to its components.

All dollar figures are nominal. Published standardized payments adjust for payment differences and do not resolve case mix, access, morbidity or all policy differences. Report both metrics. Original Medicare payment rates use the population in the CMS file. The MA participation denominator uses beneficiaries with both Part A and Part B. Percentage fields are scaled from fractions by 100. ER visits and inpatient stays can repeat. Use the published readmission percentage without constructing a new denominator. Service gaps use the selected CMS standardized per-capita fields. Asterisks and unavailable values map to null. No suppressed value is inferred.

## Comparisons

- Equal values share rank with gaps after ties. The US is excluded from ranks. Pearson correlations are descriptive and equally weight jurisdictions. No individual-level inference or causal effect follows.
- Year-over-year growth uses the prior year as denominator. Compound growth spans ten intervals. The standardized total change uses prior per-person dollars times population change plus current population times the change in per-person dollars. A residual preserves published rounding.
- Sensitivity analysis changes the minimum Original Medicare count for named areas. Unweighted area medians do not estimate the official state mean. Code breaks are not bridged.
- Use a left join on CCN with a state agreement check. Count unrated and unmatched hospitals separately. Preserve leading zeros. Changes of ownership or identifiers can affect linkage. Never sum hospital beneficiary counts to estimate unique people. Provider figures follow facility location. No member-level linkage across datasets occurs.
- Hospital payments per discharge use summed Medicare payments over summed discharges, with half-up rounding to cents. The browser lab calculates a separate unweighted mean from unrounded ratios. Submitted charges, total payments and Medicare payments are distinct.

## Governance

Three raw hashes and a projection hash protect the reviewed release from silent updates. Table contracts check keys, denominators, consistency, contact fields and spreadsheet safety. Nine fault injections run on copies. These verify specific rules and do not characterize overall data accuracy. [Review issues](docs/incidents.csv) are portfolio notes, not CMS incidents. The public dashboard has no account, write endpoint, tracker or server-side form.
