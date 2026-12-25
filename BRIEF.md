# Connecticut Medicare review
**Decision for an analytics lead** • Prioritize a service-level review of outpatient spending and check hospital coverage before comparing facilities. These public aggregates cannot identify avoidable care or estimate savings.

## 1 · What remains after standardization?

In 2024 Connecticut exceeded the national payment by $1,981.18 per Original Medicare beneficiary. The standardized difference was $453.09. Reweighting the two CT age groups to the national Original Medicare mix leaves $446.22. The age split changes the comparison by less than $7. Finer age bands and case mix could still matter.

Outpatient care alone differs by +$453.74. Inpatient rehabilitation offsets $258.98 and equipment offsets $221.40. The 17 displayed differences sum to $438.52. The $14.57 remainder has no assigned cause. Request a mutually exclusive service mapping and utilization counts before attributing changes to prices or intensity.

[Service evidence](docs/service_gaps.csv) · [Arithmetic check](docs/bridge.csv) · [Sensitivity](docs/adjusted.csv)

## 2 · Who disappears when we require stars?

The November 2026 directory supplies ratings for 86.86% of 3,044 IPPS facilities from 2024. Those hospitals account for 98.69% of discharges and 98.77% of Medicare dollars. Coverage ranges from 53.32% below 500 discharges to 99.75% at 3,000 or more. Restricting the cohort raises aggregate payment per discharge from $15,500.03 to $15,513.19. That small change cannot rule out large differences for particular groups.

Keep all facilities for spending. Present rated-only outcomes with denominator coverage. Review 78 failed matches separately from 322 linked facilities without stars. Obtain a comparable historical directory before interpreting quality over time. Hospital location and beneficiary residence answer different questions.

[Subgroups](docs/exposure.csv) · [Review queue](docs/rating_review.csv)

## 3 · What would stop publication?

Losing the leading zero in a Connecticut CCN can remove a legitimate match. Keep identifiers as text, check same-state linkage and compare the source and target key sets. In a separate test, changing one discharge count on a copy blocks release even if row count stays constant. Restore from the pinned source, rerun the check and attach a passing reconciliation before closing the case.

Geographic exclusions require a different response. Moving the CT minimum from zero to 25,000 beneficiaries retains four of nine named regions and 71.03% of statewide enrollment. The unweighted area median rises from $12,725.56 to $13,223.50. Keep the official $13,006.35 statewide value separate. Report historic counties and planning regions separately.

[Controls](docs/checks.csv) · [Review decisions](docs/actions.csv) · [Regional coverage](docs/sensitivity.csv)
