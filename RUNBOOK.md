# Rebuild and review

Use Python 3.12 from this directory. Open docs/index.html directly for an offline walkthrough. Install dependencies in a fresh virtual environment. Do not run with Python assertions disabled.

```sh
python -m pip install -r requirements.txt
python -m unittest
python pipeline.py
python verify.py
Rscript audit.R
```

Base R is optional locally. CI requires it. The committed public.json.gz contains only the selected CMS columns. To verify the raw inputs, run python acquire.py with curl available or pass a local directory containing geo.csv, inpatient.csv and quality.csv. Hash changes stop the process. For a new vintage, review fields, frequency, geography, suppression and definitions on a separate branch before changing the manifest, summary or tests.

The builder writes work/medicare.db, 49 CSV reports, a workbook and an HTML file. The verifier compares SQLite rows, all workbook cells and the exact CSV and HTML bytes. Workbook ZIP metadata can change. Run python online.py from an unmodified release checkout to compare all deployed bytes.

```sh
python -m pip install playwright duckdb==1.4.3 fastapi httpx uvicorn
python -m playwright install chromium
python smoke.py
python advanced.py
python -m uvicorn api:app --host 127.0.0.1
```

GET /reports/checks and /hospitals/070002 use read-only SQLite. The optional API is local only. For PostgreSQL, set CATALOG_DEMO_PASSWORD to a temporary random alphanumeric value, then run docker compose up --build --exit-code-from verify. No port is published. Clean up with docker compose down -v for this demo only.

Pages publishes docs from main after Windows, Ubuntu, R and container checks pass. To recover, revert the failed change and let the same checks finish. Audit the current deployment against its own commit.
