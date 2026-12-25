"""Keep residence, provider and rating cohorts separate. All values come from public aggregates."""

from acquire import SOURCE, ROOT, read
from collections import Counter, defaultdict
from statistics import mean, median, quantiles, correlation
from math import isfinite
from controls import audit

SERVICES = "Inpatient|Outpatient|Surgery centers|Skilled nursing|Inpatient rehab|Long-term hospitals|Home health|Hospice|Evaluation and management|Procedures|Tests|Imaging|Equipment|Outpatient dialysis|FQHC and rural clinics|Ambulance|Treatments".split(
    "|"
)
FIELDS = "total_enrolled parts_ab original advantage ma_pct average_age dual_pct paid_total standard_total paid_pc standard_pc stays_1k days_1k readmit_pct er_1k".split()
NE = "CT MA ME NH RI VT".split()
YEARS = range(2014, 2025)


def number(s):
    if s in ("*", "", "Not Available"):
        return None
    v = float(s)
    if not isfinite(v):
        raise ValueError("Nonfinite input")
    return int(s) if s.isdigit() else v


def measure(k, s):
    x = number(s)
    return round(x * 100, 4) if x != None and k.endswith("_pct") else x


def pct(n, d):
    return round(100 * n / d, 3) if d else None


def diff(a, b):
    return round(a - b, 4)


def group(rows, key):
    out = defaultdict(list)
    for r in rows:
        out[r[key]].append(r)
    return dict(sorted(out.items()))


def describe(xs):
    xs = [x for x in xs if x is not None]
    a, b, c = quantiles(xs, n=4, method="inclusive")
    return dict(
        n=len(xs),
        minimum=min(xs),
        q1=round(a, 3),
        median=b,
        q3=round(c, 3),
        maximum=max(xs),
    )


from decimal import Decimal, ROUND_HALF_UP


def dollars(n, d):
    return float(
        (Decimal(n) / Decimal(d)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    )


def hospital_group(rows):
    n = len(rows)
    ds = sum(r["discharges"] for r in rows)
    paid = sum(r["medicare"] for r in rows)
    rated = sum(r["stars"] != None for r in rows)
    return dict(
        facilities=n,
        discharges=ds,
        medicare=paid,
        usd_per_discharge=dollars(paid, ds),
        rated=rated,
        rated_pct=pct(rated, n),
    )


def study():
    raw = read()
    d = {
        "sources": [
            dict(
                dataset=k,
                modified=s["modified"],
                source_rows=raw[k]["total"],
                retained=len(raw[k]["rows"]),
                sha256=s["sha256"],
                page=s["source"],
                download=s["url"],
            )
            for k, s in SOURCE.items()
        ]
    }
    geo = raw["geo"]["rows"]
    panel = []
    counties = []
    excluded = []
    services = []
    for r in geo:
        year = int(r[0])
        area = "US" if r[1] == "National" else r[2]
        age = r[4]
        vals = {k: measure(k, v) for k, v in zip(FIELDS, r[5:20], strict=True)}
        if r[1] == "County":
            state = area[:2]
            counties.append(
                dict(
                    year=year,
                    state=state,
                    region=area,
                    code=r[3],
                    status=(
                        "Unknown area"
                        if "UNKNOWN" in area.upper()
                        else "Withheld" if vals["standard_pc"] == None else "Published"
                    ),
                    **{
                        k: vals[k]
                        for k in [
                            "original",
                            "paid_pc",
                            "standard_pc",
                            "stays_1k",
                            "er_1k",
                            "readmit_pct",
                            "ma_pct",
                        ]
                    }
                )
            )
        elif area in ["Territory", "ZZ", "PR", "VI"]:
            excluded.append(
                dict(year=year, area=area, age=age, reason="Outside 50 states + DC")
            )
        else:
            panel.append(dict(year=year, area=area, age=age, **vals))
            if age == "All" and (year == 2024 or area in ["US", "CT"]):
                for k, s in zip(SERVICES, r[20:], strict=True):
                    services.append(
                        dict(year=year, area=area, service=k, standard_pc=number(s))
                    )
    idx = {(r["year"], r["area"], r["age"]): r for r in panel}
    assert len(idx) == len(panel) == 52 * 11 * 3
    states = sorted({r["area"] for r in panel} - {"US"})
    d.update(panel=panel, excluded=excluded, services=services)
    base = [r for r in panel if r["age"] == "All"]
    d["bi"] = base
    d["age_bands"] = [r for r in panel if r["age"] != "All" and r["year"] == 2024]
    d["new_england"] = [r for r in base if r["area"] in NE + ["US"]]
    for (
        k
    ) in "benchmarks ranks spreads movement growth service_gaps associations decomposition readmission activity".split():
        d[k] = []
    for year in YEARS:
        us = idx[year, "US", "All"]
        cohort = [idx[year, s, "All"] for s in states]
        for k in [
            "paid_pc",
            "standard_pc",
            "er_1k",
            "stays_1k",
            "days_1k",
            "readmit_pct",
            "ma_pct",
            "dual_pct",
        ]:
            d["spreads"].append(
                dict(year=year, metric=k, **describe([r[k] for r in cohort]))
            )
            if k != "standard_pc":
                d["associations"].append(
                    dict(
                        year=year,
                        metric=k,
                        pearson=round(
                            correlation(
                                [r[k] for r in cohort],
                                [r["standard_pc"] for r in cohort],
                            ),
                            5,
                        ),
                        units=len(cohort),
                    )
                )
        for r in cohort:
            s = r["area"]
            gaps = {
                k: diff(r[k], us[k])
                for k in ["paid_pc", "standard_pc", "er_1k", "stays_1k", "readmit_pct"]
            }
            d["benchmarks"].append(
                dict(
                    year=year,
                    area=s,
                    **gaps,
                    standard_gap_pct=pct(gaps["standard_pc"], us["standard_pc"])
                )
            )
            ranks = {
                k: 1 + sum(a[k] > r[k] for a in cohort)
                for k in ["paid_pc", "standard_pc", "er_1k", "stays_1k", "readmit_pct"]
            }
            d["ranks"].append(
                dict(
                    year=year,
                    area=s,
                    **ranks,
                    rank_shift=ranks["standard_pc"] - ranks["paid_pc"]
                )
            )
            d["readmission"].append(
                dict(
                    year=year,
                    area=s,
                    readmit_pct=r["readmit_pct"],
                    national_pct=us["readmit_pct"],
                    gap_pp=gaps["readmit_pct"],
                )
            )
            d["activity"].append(
                dict(
                    year=year,
                    area=s,
                    er_1k=r["er_1k"],
                    stays_1k=r["stays_1k"],
                    days_1k=r["days_1k"],
                    days_per_stay=round(r["days_1k"] / r["stays_1k"], 3),
                )
            )
            if year > 2014:
                prev = idx[year - 1, s, "All"]
                d["movement"].append(
                    dict(
                        year=year,
                        area=s,
                        **{
                            k: pct(r[k] - prev[k], prev[k])
                            for k in [
                                "original",
                                "standard_total",
                                "standard_pc",
                                "er_1k",
                                "stays_1k",
                            ]
                        }
                    )
                )
                vol = (r["original"] - prev["original"]) * prev["standard_pc"]
                unit = r["original"] * (r["standard_pc"] - prev["standard_pc"])
                delta = r["standard_total"] - prev["standard_total"]
                d["decomposition"].append(
                    dict(
                        year=year,
                        area=s,
                        change_usd=delta,
                        volume_usd=round(vol, 2),
                        per_person_usd=round(unit, 2),
                        rounding_usd=round(delta - vol - unit, 2),
                    )
                )
            if year == 2024:
                start = idx[2014, s, "All"]
                d["growth"].append(
                    dict(
                        area=s,
                        **{
                            k: round(((r[k] / start[k]) ** 0.1 - 1) * 100, 3)
                            for k in [
                                "standard_pc",
                                "original",
                                "paid_pc",
                                "er_1k",
                                "stays_1k",
                            ]
                        }
                    )
                )
    us_services = {
        (r["year"], r["service"]): r["standard_pc"]
        for r in services
        if r["area"] == "US"
    }
    for r in services:
        if r["area"] == "US":
            continue
        ref = us_services[r["year"], r["service"]]
        d["service_gaps"].append(
            dict(
                **r,
                national_pc=ref,
                gap_usd=(
                    diff(r["standard_pc"], ref) if r["standard_pc"] != None else None
                )
            )
        )
    d["counties"] = [r for r in counties if r["year"] == 2024 and r["state"] in states]
    d["ct_regions"] = [
        dict(**r, basis="Legacy counties" if r["year"] < 2022 else "Planning regions")
        for r in counties
        if r["state"] == "CT" and r["status"] != "Unknown area"
    ]
    d["boundaries"] = [
        dict(
            year=y,
            areas=len(rs),
            codes=" / ".join(r["code"] for r in rs),
            basis=rs[0]["basis"],
        )
        for y, rs in group(d["ct_regions"], "year").items()
    ]
    d["coverage"] = []
    d["sensitivity"] = []
    for s, rs in group(d["counties"], "state").items():
        valid = [r for r in rs if r["status"] == "Published"]
        d["coverage"].append(
            dict(
                state=s,
                areas=len(rs),
                available=len(valid),
                unknown=sum(x["status"] == "Unknown area" for x in rs),
                withheld=sum(x["status"] == "Withheld" for x in rs),
                readmit_available=sum(r["readmit_pct"] != None for r in valid),
            )
        )
        for floor in [0, 1000, 5000, 10000, 25000]:
            pool = [r for r in valid if r["original"] >= floor]
            d["sensitivity"].append(
                dict(
                    state=s,
                    floor=floor,
                    included=len(pool),
                    excluded=len(rs) - len(pool),
                    median_pc=median(r["standard_pc"] for r in pool) if pool else None,
                    published_state=idx[2024, s, "All"]["standard_pc"],
                )
            )
    hospitals = []
    q = {r[0]: r for r in raw["quality"]["rows"]}
    assert len(q) == len(raw["quality"]["rows"])
    for ccn, name, s, n, charges, allpay, pay, ds, days in raw["inpatient"]["rows"]:
        z = q.get(ccn)
        match = "No match" if not z else "State mismatch" if z[1] != s else "Matched"
        qual = z if match == "Matched" else None
        stars = number(qual[5]) if qual else None
        hospitals.append(
            dict(
                ccn=ccn,
                hospital=name,
                state=s,
                discharges=int(ds),
                covered_days=int(days),
                charges=int(charges),
                all_payments=int(allpay),
                medicare=int(pay),
                usd_per_discharge=dollars(int(pay), int(ds)),
                link=match,
                stars=stars,
                rating_status="Rated" if stars else "Unavailable" if qual else match,
                kind=qual[2] if qual else "Unlinked",
                ownership=qual[3] if qual else "Unlinked",
                emergency=qual[4] if qual else "Unlinked",
            )
        )
    d["hospitals"] = hospitals
    d["ct_hospitals"] = [r for r in hospitals if r["state"] == "CT"]
    d["hospital_states"] = [
        dict(state=s, **hospital_group(rs))
        for s, rs in group(hospitals, "state").items()
    ]
    d["payment_mix"] = [
        dict(
            state=s,
            charges=sum(r["charges"] for r in rs),
            all_payments=sum(r["all_payments"] for r in rs),
            medicare=sum(r["medicare"] for r in rs),
            **describe([r["usd_per_discharge"] for r in rs])
        )
        for s, rs in group(hospitals, "state").items()
    ]
    d["linkage"] = [
        dict(outcome=k, **hospital_group(rs))
        for k, rs in group(hospitals, "rating_status").items()
    ]
    d["unlinked"] = [
        dict(ccn=r["ccn"], state=r["state"], reason=r["rating_status"])
        for r in hospitals
        if not r["stars"]
    ]
    for k in ["kind", "ownership", "emergency"]:
        d[k] = [
            dict(category=a, **hospital_group(rs))
            for a, rs in group(hospitals, k).items()
        ]
    d["ratings"] = []
    for s, rs in {"All IPPS": hospitals, **group(hospitals, "state")}.items():
        for stars in [1, 2, 3, 4, 5, None]:
            d["ratings"].append(
                dict(
                    state=s,
                    stars=str(stars or "Missing"),
                    facilities=sum(r["stars"] == stars for r in rs),
                    denominator=len(rs),
                )
            )
    d["hospital_bands"] = []
    for s, rs in group(hospitals, "state").items():
        for low, high in [(0, 500), (500, 1500), (1500, 3000), (3000, 1000000)]:
            sub = [r for r in rs if low <= r["discharges"] < high]
            if sub:
                d["hospital_bands"].append(
                    dict(
                        state=s,
                        from_inclusive=low,
                        to_exclusive=high,
                        **hospital_group(sub)
                    )
                )
    d["suppression"] = [
        dict(
            field=f,
            rows=len(geo),
            suppressed=sum(r[i] == "*" for r in geo),
            blank=sum(not r[i] for r in geo),
        )
        for i, f in enumerate(SOURCE["geo"]["fields"])
        if i >= 5
    ]
    audit(d, raw)
    return d
