"""Reproduce the locked, minimal extracts. No local records or credentials required."""

from pathlib import Path
import json, csv, hashlib, gzip, io, sys, subprocess, tempfile

ROOT = Path(__file__).resolve().parent
SOURCE = json.loads((ROOT / "sources.json").read_text(encoding="utf8"))
SNAP = ROOT / "public.json.gz"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def extract(folder):
    bundle = {}
    for name, s in SOURCE.items():
        f = folder / (name + ".csv")
        if not f.exists():
            subprocess.run(
                [
                    "curl",
                    "-fLsS",
                    "--retry",
                    "3",
                    "--max-time",
                    "180",
                    s["url"],
                    "-o",
                    str(f),
                ],
                check=True,
            )
        content = f.read_bytes()
        if digest(content) != s["sha256"]:
            raise ValueError(name + " source changed. Review new vintage first.")
        it = csv.reader(io.StringIO(content.decode("utf-8-sig")))
        headers = next(it)
        cols = [headers.index(k) for k in s["fields"]]
        rows = []
        for n, r in enumerate(it, 1):
            if len(r) != len(headers):
                raise ValueError(name + " schema")
            if (
                name == "geo"
                and r[1] == "County"
                and r[0] != "2024"
                and not r[3].startswith("09")
            ):
                continue
            rows.append([r[i] for i in cols])
        bundle[name] = {"rows": rows, "total": n}
    return json.dumps(bundle, separators=(",", ":")).encode()


def read():
    b = gzip.decompress(SNAP.read_bytes())
    if digest(b) != (ROOT / "snapshot.txt").read_text().strip():
        raise ValueError("Snapshot mismatch")
    return json.loads(b)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        data = extract(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(tmp))
        if digest(data) != (ROOT / "snapshot.txt").read_text().strip():
            raise ValueError("Projection changed")
        SNAP.write_bytes(gzip.compress(data, mtime=0))
        print(digest(data))
