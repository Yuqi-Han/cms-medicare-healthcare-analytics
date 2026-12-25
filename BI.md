# Desktop authoring kit

Use docs/bi.csv as Geo at area-year grain, docs/hospitals.csv as Hospitals at facility grain, and docs/counties.csv as a separate local-area fact. Import CCN and geography codes as text. Preserve nulls. Treat stars as a nullable number. Never join these facts by state alone. Use a separate calendar dimension for geographic trends and keep provider location distinct from residence.

**Power BI** — Paste PowerQuery.pq into a blank query named Geo. Use anonymous public access or select the local file. Load Hospitals separately, then add Measures.dax definitions individually. Apply RiskTheme.json. Use direct Geo area and year single-select slicers for the gap card. Plot actual and standardized payments over year. Display provider discharge volume and payment on a separate page. Divide published percentage-point values by 100 before applying percentage formatting.

**Tableau** — Connect to the two CSVs separately. Use Tableau.txt for the calculated fields. Place year and area in the geographic view. Keep area as an ordinary dimension filter after the fixed calculation so the US row remains available. Use the provider source for discharge-weighted payments and rated share. Keep missing stars in the denominator.

**Acceptance** — CT, 2024 yields a standardized payment of $13,006.35 and a gap of $453.09. The CT provider source has 25 facilities and $17,592.71 per discharge. The full provider set has 2,644 rated records of 3,044. Compare against docs/reconciliation.csv. This is an authoring kit without native desktop workbooks.
