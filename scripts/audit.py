"""Emit a consistent read-only snapshot and benchmark representative queries."""

import csv
import json
import re

import psycopg

from ica.pipeline import ROOT, load_dotenv

load_dotenv(ROOT / ".env")
out = ROOT / "out"
out.mkdir(exist_ok=True)
with psycopg.connect() as c:
    c.execute("set transaction isolation level repeatable read, read only")
    for query in re.findall(
        r"^-- Q\d+ [^\n]+\n[^;]+;", (ROOT / "sql/questions.sql").read_text(), re.M
    ):
        code = query[3:6]
        cur = c.execute(query)
        rows = cur.fetchall()
        with (out / (code + ".csv")).open("w", newline="", encoding="utf8") as f:
            writer = csv.writer(f)
            writer.writerow([col.name for col in cur.description])
            writer.writerows(rows)
        print(code, len(rows))
        if code in ("Q01", "Q08", "Q17"):
            plan = c.execute(
                "explain (analyze,buffers,format json) " + query
            ).fetchone()[0]
            (out / (code + ".json")).write_text(json.dumps(plan, indent=2))
    print(
        "Reader grants",
        c.execute("""select has_table_privilege('ica_bi','analytics.bi_orders','select'),
 has_table_privilege('ica_bi','analytics.bi_orders','update'),has_schema_privilege('ica_bi','raw','usage')""").fetchone()
        if c.execute("select 1 from pg_roles where rolname='ica_bi'").fetchone()
        else "role absent",
    )
