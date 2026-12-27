"""Validate two completed ICA builds in the dedicated test database."""

import hashlib
import subprocess
import sys

import psycopg

from ica.pipeline import ROOT, load_dotenv

load_dotenv(ROOT / ".env")


def snapshot():
    subprocess.run([sys.executable, "-m", "ica.pipeline", "--rebuild"], check=True)
    result = {}
    for f in sorted((ROOT / "out").glob("*.csv")):
        result[f.name] = hashlib.sha256(f.read_bytes()).hexdigest()
    with psycopg.connect() as c:
        print(c.execute("select version()").fetchone()[0])
        for table, keys in [
            ("orders", "order_id"),
            ("order_items", "order_id,line"),
            ("payments", "order_id,seq"),
            ("reviews", "order_id,review_id"),
        ]:
            h = hashlib.sha256()
            with c.cursor().copy(
                f"copy (select * from dw.fact_{table} order by {keys}) to stdout with csv"
            ) as stream:
                for block in stream:
                    h.update(block)
            result[table] = h.hexdigest()
    for k, v in result.items():
        print(k, v)
    return result


if __name__ == "__main__":
    if sys.argv[1:] != ["--rebuild-twice"]:
        raise SystemExit("Pass --rebuild-twice to replace ICA schemas twice")
    a = snapshot()
    b = snapshot()
    if a != b:
        raise ValueError("Hash mismatch")
    print("PASS: two identical builds across four facts and CSV exports")
