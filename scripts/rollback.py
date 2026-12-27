"""Inject a failure in a transaction. Requires an existing, disposable ICA build."""

import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

from psycopg.errors import DivisionByZero

from ica import pipeline as p

if __name__ == "__main__":
    if sys.argv[1:] != ["--test-rollback"]:
        raise SystemExit("Pass --test-rollback on the dedicated local database")
    p.load_dotenv(p.ROOT / ".env")
    with p.psycopg.connect(autocommit=True) as c:
        if c.info.dbname != "intelligent_commerce":
            raise ValueError(c.info.dbname)
        c.execute("select pg_advisory_lock(743718)")
        query = "select 'dw.fact_orders'::regclass::oid, count(*), sum(gmv) from dw.fact_orders"
        before = c.execute(query).fetchone()
        print("Before", before)
        z = p.sources()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            (path / "sql").mkdir()
            (path / "sql" / "99_fault.sql").write_text("select 1/0;")
            try:
                with c.transaction(), patch.object(p, "ROOT", path):
                    run = c.execute(
                        "insert into audit.runs(status) values('failure injection') returning id"
                    ).fetchone()[0]
                    p.build(c, z, run)
                    raise RuntimeError("Fault missing")
            except DivisionByZero:
                print("Expected SQL failure after raw load")
        after = c.execute(query).fetchone()
        print("After", after)
        if before != after:
            raise RuntimeError("Lost published build")
        print("PASS: object identity, count and GMV preserved")
