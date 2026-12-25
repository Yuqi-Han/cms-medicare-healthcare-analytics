"""Independent rollups across three engines, with public-only API smoke checks."""

from api import app, query
from acquire import read
from pipeline import DB, SQL
import asyncio, os, sys, httpx, duckdb


async def routes():
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as c:
        for k in "bi checks hospital_states ratings ranks incidents ct_regions".split():
            assert (await c.get("/reports/" + k)).json() == query("select * from " + k)
        assert (await c.post("/reports/bi")).status_code == 405
        assert (await c.get("/reports/private")).status_code == 404
        assert (await c.get("/hospitals/070002")).json()["state"] == "CT"
        assert (await c.get("/hospitals/unknown")).status_code == 404


if __name__ == "__main__":
    asyncio.run(routes())
    source = read()
    stars = {
        (z[0], z[1]): int(z[5]) for z in source["quality"]["rows"] if z[5].isdigit()
    }
    records = [
        (r[0], r[2], int(r[7]), int(r[6]), stars.get((r[0], r[2])))
        for r in source["inpatient"]["rows"]
    ]
    schema = "hospitals(ccn varchar primary key,state varchar,discharges integer,medicare bigint,stars integer)"
    expected = [tuple(r.values()) for r in query(SQL)]
    file = DB.with_name("hospitals.parquet")
    with duckdb.connect(config={"threads": 2}) as db:
        db.execute("create table " + schema)
        db.executemany("insert into hospitals values (?,?,?,?,?)", records)
        file.unlink(missing_ok=True)
        db.table("hospitals").write_parquet(str(file))
        assert (
            db.execute(
                SQL.replace("FROM hospitals", "FROM read_parquet(?)"), [str(file)]
            ).fetchall()
            == expected
        )
    print("API, SQLite and Parquet matched", flush=True)
    if "--postgres" in sys.argv:
        import psycopg

        with psycopg.connect(
            os.environ["CATALOG_DSN"],
            connect_timeout=15,
            options="-c statement_timeout=25000",
        ) as pg:
            pg.execute("create temp table " + schema)
            with pg.cursor().copy("copy hospitals from stdin") as c:
                for r in records:
                    c.write_row(r)
            assert pg.execute(SQL).fetchall() == expected
        print("PostgreSQL matched")
