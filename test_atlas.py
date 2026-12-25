import unittest, sqlite3
from acquire import read
from analytics import study, number
from controls import rules
from pipeline import save

S = read()
D = study()
with sqlite3.connect(":memory:") as db:
    save(db, D)
geo = {(r[0], r[1], r[2], r[4]): r for r in S["geo"]["rows"]}
inpatient = {r[0]: r for r in S["inpatient"]["rows"]}
directory = {r[0]: r for r in S["quality"]["rows"]}


class Reconciliation(unittest.TestCase):
    def test_scope(self):
        self.assertEqual(
            [len(D[k]) for k in ["panel", "bi", "hospitals", "counties"]],
            [1716, 572, 3044, 3193],
        )

    def test_missing(self):
        for k in ["*", "", "Not Available"]:
            self.assertIsNone(number(k))
        self.assertEqual(number("0"), 0)
        for k in ["NaN", "inf", "mistyped"]:
            self.assertRaises(ValueError, number, k)

    def test_controls(self):
        self.assertTrue(all(x["status"] == "Pass" for x in D["checks"]))
        self.assertEqual(len(D["probes"]), 9)
        self.assertTrue(
            all(x["detected"] == 1 and not x["after_restore"] for x in D["probes"])
        )

    def test_injection(self):
        h = D["hospitals"][:1]
        self.assertEqual(rules(h * 2)["Duplicate provider"], 1)
        self.assertEqual(rules([dict(h[0], hospital="=1+1")])["Spreadsheet safety"], 1)

    def test_benchmark(self):
        ct = next(r for r in D["benchmarks"] if r["year"] == 2024 and r["area"] == "CT")
        self.assertEqual((ct["paid_pc"], ct["standard_pc"]), (1981.18, 453.09))

    def test_linkage(self):
        self.assertEqual(
            {r["outcome"]: r["facilities"] for r in D["linkage"]},
            {"Rated": 2644, "Unavailable": 322, "No match": 78},
        )

    def test_denominator(self):
        c = D["ct_hospitals"]
        self.assertEqual(sum(r["discharges"] for r in c), 74575)
        self.assertEqual(sum(r["medicare"] for r in c), 1311976083)

    def test_boundary(self):
        a = {r["year"]: r for r in D["boundaries"]}
        self.assertEqual((a[2021]["areas"], a[2022]["areas"]), (8, 9))
        self.assertTrue(
            set(a[2021]["codes"].split(" / ")).isdisjoint(a[2022]["codes"].split(" / "))
        )

    def test_bridge(self):
        for r in D["decomposition"]:
            self.assertAlmostEqual(
                r["change_usd"],
                r["volume_usd"] + r["per_person_usd"] + r["rounding_usd"],
                2,
            )

    def test_threshold(self):
        for r in D["sensitivity"]:
            self.assertEqual(
                r["included"],
                sum(
                    x["state"] == r["state"]
                    and x["status"] == "Published"
                    and x["original"] >= r["floor"]
                    for x in D["counties"]
                ),
            )

    def test_dimension(self):
        self.assertEqual(len({(x["area"], x["year"]) for x in D["bi"]}), 572)

    def test_published_rates(self):
        for r in D["ratings"]:
            self.assertEqual(
                sum(x["facilities"] for x in D["ratings"] if x["state"] == r["state"]),
                r["denominator"],
            )


def validate(self, k, r):
    if k == "hospitals":
        a = inpatient[r["ccn"]]
        self.assertEqual(
            (a[1], a[2], int(a[6]), int(a[7])),
            (r["hospital"], r["state"], r["medicare"], r["discharges"]),
        )
        q = directory.get(a[0])
        self.assertEqual(r["stars"], number(q[5]) if q and q[1] == a[2] else None)
        self.assertEqual(
            round(r["usd_per_discharge"] * 100),
            (200 * int(a[6]) + int(a[7])) // (2 * int(a[7])),
        )
    elif k == "panel":
        area = r["area"]
        a = geo[
            str(r["year"]),
            "National" if area == "US" else "State",
            "National" if area == "US" else area,
            r["age"],
        ]
        self.assertEqual(int(a[7]), r["original"])
        self.assertEqual(float(a[15]), r["standard_pc"])
        self.assertAlmostEqual(float(a[18]) * 100, r["readmit_pct"])
    else:
        a = geo["2024", "County", r["region"], "All"]
        self.assertEqual(a[3], r["code"])
        self.assertEqual(None if a[15] == "*" else float(a[15]), r["standard_pc"])


for k in ["panel", "hospitals", "counties"]:
    for i, r in enumerate(D[k]):
        setattr(
            Reconciliation, f"test_{k}_{i}", lambda self, k=k, r=r: validate(self, k, r)
        )
