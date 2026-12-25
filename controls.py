"""Publication checks. Injected faults stay in temporary copies."""

from acquire import SOURCE
import re
from collections import Counter


def rules(rows):
    return {
        "Duplicate provider": len(rows) - len({r["ccn"] for r in rows}),
        "CCN length": sum(not re.fullmatch("[0-9]{6}", r["ccn"]) for r in rows),
        "Invalid denominator": sum(r["discharges"] <= 0 for r in rows),
        "Missing label": sum(not r["hospital"] for r in rows),
        "Rating domain": sum(r["stars"] not in (None, 1, 2, 3, 4, 5) for r in rows),
        "Negative payment": sum(r["medicare"] < 0 for r in rows),
        "Rating consistency": sum(
            (r["stars"] is None) != (r["rating_status"] != "Rated") for r in rows
        ),
        "Unapproved field": sum(
            set(r)
            != set(
                "ccn hospital state discharges covered_days charges all_payments medicare usd_per_discharge link stars rating_status kind ownership emergency".split()
            )
            for r in rows
        ),
        "Spreadsheet safety": sum(
            any(
                isinstance(v, str) and v.lstrip().startswith(("=", "+", "-", "@"))
                for v in r.values()
            )
            for r in rows
        ),
    }


def audit(d, raw):
    h = d["hospitals"]
    clean = rules(h)
    d["checks"] = []
    for i, (k, v) in enumerate(clean.items()):
        d["checks"].append(
            dict(
                control=k,
                exceptions=v,
                owner="Provider data",
                status="Pass" if v == 0 else "Block",
            )
        )
    d["probes"] = []
    for name, edit in zip(
        clean,
        [
            None,
            dict(ccn="1234"),
            dict(discharges=0),
            dict(hospital=""),
            dict(stars=9),
            dict(medicare=-1),
            dict(stars=1, rating_status="Unavailable"),
            dict(phone="EXAMPLE"),
            dict(hospital="=1+1"),
        ],
        strict=True,
    ):
        z = h[:]
        if edit:
            z[0] = dict(z[0], **edit)
        else:
            z.append(h[0])
        hits = rules(z)[name]
        z[:] = h
        retest = rules(z)[name]
        d["probes"].append(
            dict(
                control=name,
                injected=1,
                detected=hits,
                after_restore=retest,
                result="Pass" if hits == 1 and not retest else "Block",
            )
        )
    a = d["panel"]
    for k, v in [
        (
            "Enrollment identity",
            sum(r["parts_ab"] != r["original"] + r["advantage"] for r in a),
        ),
        (
            "Per capita within one cent",
            sum(abs(r["paid_total"] / r["original"] - r["paid_pc"]) > 0.01 for r in a),
        ),
        (
            "Standardized within one cent",
            sum(
                abs(r["standard_total"] / r["original"] - r["standard_pc"]) > 0.01
                for r in a
            ),
        ),
        ("County key", len(d["counties"]) - len({r["code"] for r in d["counties"]})),
        ("No provider fanout", abs(len(h) - raw["inpatient"]["total"])),
        (
            "Projection excludes contacts",
            sum(
                bool(re.search("address|phone|zip|street", f, re.I))
                for s in SOURCE.values()
                for f in s["fields"]
            ),
        ),
    ]:
        d["checks"].append(
            dict(
                control=k,
                exceptions=v,
                owner="Validation",
                status="Pass" if not v else "Block",
            )
        )
    d["incidents"] = [
        dict(
            case_id="DQ-01",
            issue="CT geography changed",
            count=1,
            owner="Geography",
            action="Partition trend at 2022",
            status="Mitigated",
        ),
        dict(
            case_id="DQ-02",
            issue="No same-state identifier match",
            count=sum(r["link"] != "Matched" for r in h),
            owner="Linkage",
            action="Keep unmatched records without stars",
            status="Review",
        ),
        dict(
            case_id="DQ-03",
            issue="Matched without stars",
            count=sum(r["rating_status"] == "Unavailable" for r in h),
            owner="Reporting",
            action="Show separate coverage denominator",
            status="Disclosed",
        ),
        dict(
            case_id="DQ-04",
            issue="Named county rows without spending",
            count=sum(r["status"] == "Withheld" for r in d["counties"]),
            owner="Privacy",
            action="Leave missing and omit from ranking",
            status="Disclosed",
        ),
    ]
    d["lineage"] = [
        dict(
            dataset=k,
            field=f,
            ordinal=i + 1,
            role="Public aggregate" if k == "geo" else "Public facility",
            destination={
                "geo": "Residence analytics",
                "quality": "Coverage and ratings",
                "inpatient": "Hospital economics",
            }[k],
        )
        for k, x in SOURCE.items()
        for i, f in enumerate(x["fields"])
    ]
    d["definitions"] = [
        dict(metric=k, meaning=m, aggregation=a)
        for k, m, a in [
            (
                "original",
                "Original Medicare population in this file",
                "Use CMS published geography",
            ),
            (
                "ma_pct",
                "MA participation among Part A and B enrollees, percent",
                "Use published rate",
            ),
            (
                "paid_pc",
                "Actual payment per Original Medicare beneficiary, USD",
                "Use published value",
            ),
            (
                "standard_pc",
                "Standardized payment per beneficiary, USD",
                "Keep distinct from actual payments",
            ),
            (
                "readmit_pct",
                "Reported acute hospital readmission percentage",
                "Never average across areas",
            ),
            (
                "stays_1k",
                "Covered inpatient stays per 1,000 beneficiaries",
                "Use published rate",
            ),
            (
                "er_1k",
                "Emergency room visits per 1,000 beneficiaries",
                "Visits can repeat",
            ),
            ("dual_pct", "Dual eligibility percentage", "Use published rate"),
            (
                "usd_per_discharge",
                "Medicare inpatient payments per discharge",
                "Sum payments divided by sum discharges",
            ),
            (
                "stars",
                "Hospital overall rating in later directory",
                "Counts by category with unavailable shown",
            ),
            (
                "rank_shift",
                "Standardized rank minus actual rank",
                "Positive moves down descending order",
            ),
            (
                "volume_usd",
                "Change in enrollment times prior standardized per capita",
                "Accounting identity only",
            ),
            (
                "per_person_usd",
                "Per capita change times current enrollment",
                "Accounting identity only",
            ),
        ]
    ]
    if any(r["status"] == "Block" for r in d["checks"]) or any(
        r["result"] == "Block" for r in d["probes"]
    ):
        raise ValueError(d["checks"])
