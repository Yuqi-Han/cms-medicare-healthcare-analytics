"""Read-only GET endpoints for the local snapshot."""

import sqlite3
from contextlib import closing
from fastapi import FastAPI, HTTPException
from pipeline import DB

app = FastAPI(title="Medicare Atlas", version="1.0")


def query(sql, args=()):
    with closing(sqlite3.connect(DB.as_uri() + "?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        return [dict(r) for r in db.execute(sql, args)]


@app.get("/reports/{name}")
def reports(name: str):
    if (
        name
        not in "bi checks hospital_states ratings ranks incidents ct_regions".split()
    ):
        raise HTTPException(404)
    return query(f'select * from "{name}"')


@app.get("/hospitals/{ccn}")
def detail(ccn: str):
    rows = query("select * from hospitals where ccn=?", (ccn,))
    if not rows:
        raise HTTPException(404)
    return rows[0]
