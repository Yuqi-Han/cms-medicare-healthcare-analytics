from analytics import study
from acquire import ROOT
from pathlib import Path
import sqlite3, json, csv, xlsxwriter
from contextlib import closing

SITE = ROOT / "docs"
DB = ROOT / "work" / "medicare.db"
SQL = (ROOT / "sql/reconcile.sql").read_text()


def save(db, data):
    from assurance import extend, reconcile
    extend(data)
    for table, rows in data.items():
        if not rows:
            continue

        def dtype(key):
            values = {type(r[key]) for r in rows if r[key] != None}
            return "TEXT" if str in values else "REAL" if float in values else "INTEGER"

        columns = ",".join(f'"{k}" {dtype(k)}' for k in rows[0])
        for r in rows:
            assert list(r) == list(rows[0])
            assert not any(
                isinstance(v, str) and v.lstrip().startswith(("=", "+", "-", "@"))
                for v in r.values()
            )
        db.execute(f'create table "{table}" ({columns})')
        db.executemany(
            f'insert into "{table}" values (' + ",".join("?" for _ in rows[0]) + ")",
            [tuple(r.values()) for r in rows],
        )
    db.execute("CREATE UNIQUE INDEX facility ON hospitals(ccn)")
    db.execute("CREATE UNIQUE INDEX residence ON panel(year,area,age)")
    assert (
        db.execute(SQL).fetchall()
        == db.execute(
            "select state,facilities,discharges,medicare,rated from hospital_states order by state"
        ).fetchall()
    )
    assert (
        db.execute((ROOT / "sql/variation.sql").read_text()).fetchall()
        == db.execute(
            "select year,area,paid_pc,standard_pc from ranks order by year,area"
        ).fetchall()
    )
    cursor = db.execute(SQL)
    data["reconciliation"] = [
        dict(zip([d[0] for d in cursor.description], r)) for r in cursor
    ]
    reconcile(db,data)
    db.commit()


def render(data, path):
    path.mkdir(exist_ok=True)
    with xlsxwriter.Workbook(
        path / "medicare.xlsx", {"strings_to_formulas": False, "strings_to_urls": False}
    ) as book:
        fmt = book.add_format(
            {
                "bold": True,
                "font_size": 14,
                "font_color": "white",
                "bg_color": "#163552",
                "valign": "vcenter",
            }
        )
        idx = book.add_worksheet("Index")
        idx.set_column(0, 1, 28)
        idx.write_row(0, 0, ["Medicare Atlas", "Rows"], fmt)
        for i, (k, rows) in enumerate(data.items(), 1):
            with (path / (k + ".csv")).open("w", encoding="utf8", newline="") as f:
                if not rows:
                    f.write("status\n")
                    continue
                writer = csv.DictWriter(
                    f, fieldnames=list(rows[0]), lineterminator="\n"
                )
                writer.writeheader()
                writer.writerows(rows)
            if not rows:
                idx.write(i, 0, k)
                idx.write(i, 1, 0)
                s = book.add_worksheet(k)
                s.write(0, 0, "No findings")
                continue
            idx.write_url(i, 0, "internal:" + k + "!A1", string=k)
            idx.write(i, 1, len(rows))
            s = book.add_worksheet(k)
            s.merge_range(
                0, 0, 0, len(rows[0]) - 1, "CMS PUBLIC    /    " + k.upper(), fmt
            )
            s.set_row(0, 32)
            s.freeze_panes(3, 1)
            s.add_table(
                2,
                0,
                len(rows) + 2,
                len(rows[0]) - 1,
                {
                    "columns": [{"header": a} for a in rows[0]],
                    "style": "Table Style Medium 2",
                },
            )
            for j, a in enumerate(rows[0]):
                s.set_column(
                    j,
                    j,
                    min(64, max([18, len(a) + 3] + [len(str(r[a])) + 2 for r in rows])),
                )
            for j, r in enumerate(rows, 3):
                s.write_row(j, 0, list(r.values()))
    text = (
        (ROOT / "template.html")
        .read_text(encoding="utf8")
        .replace(
            "__DATA__", json.dumps(data, separators=(",", ":")).replace("<", "\\u003c")
        )
    )
    (path / "index.html").write_bytes(text.encode())
    from desktop import build as desktop_build
    desktop_build(path,data)
    import hashlib
    files={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(path.iterdir(),key=lambda f:f.name) if f.suffix in (".csv",".twbx",".zip",".html")}
    manifest=dict(version="2.0",sources=data["sources"],checks=len(data["checks"]),sha256=files)
    (path/"release_manifest.json").write_bytes(json.dumps(manifest,indent=2).encode())


def build():
    data = study()
    DB.parent.mkdir(exist_ok=True)
    new = DB.with_suffix(".new")
    new.unlink(missing_ok=True)
    with closing(sqlite3.connect(new)) as db:
        save(db, data)
    render(data, SITE)
    new.replace(DB)
    print(len(data), "reports verified")


if __name__ == "__main__":
    build()
