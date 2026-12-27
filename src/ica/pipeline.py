"""Run from the checkout. All business tables are replaced atomically."""

import argparse
import hashlib
import json
import shutil
import urllib.request
import zipfile
from pathlib import Path

import pandas as pd
import psycopg
from dotenv import load_dotenv
from psycopg.types.json import Jsonb

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
SPEC = json.loads((ROOT / "sources.json").read_text())
URL = "https://www.kaggle.com/api/v1/datasets/download/olistbr/brazilian-ecommerce"
SCHEMAS = ("analytics", "dw", "staging", "raw")


def sources():
    DATA.mkdir(exist_ok=True)
    z = DATA / "olist.zip"
    if not z.exists():
        tmp = z.with_suffix(".part")
        with urllib.request.urlopen(URL, timeout=120) as response, tmp.open("wb") as f:
            shutil.copyfileobj(response, f)
        if not zipfile.is_zipfile(tmp):
            raise ValueError("Download the official archive manually as data/olist.zip")
        tmp.replace(z)
    with zipfile.ZipFile(z) as archive:
        for name, s in SPEC.items():
            with archive.open(s["file"]) as f:
                if hashlib.file_digest(f, "sha256").hexdigest() != s["sha256"]:
                    raise ValueError(f"Unexpected source version: {name}")
    return z


def ingest(c, z, run):
    profile = []
    with zipfile.ZipFile(z) as archive:
        for name, s in SPEC.items():
            cols = s["columns"]
            c.execute(
                f"CREATE TABLE raw.{name} ("
                + ", ".join(x + " text" for x in cols)
                + ")"
            )
            with (
                archive.open(s["file"]) as f,
                c.cursor().copy(
                    f"COPY raw.{name} FROM STDIN (FORMAT CSV, HEADER, ENCODING 'UTF8')"
                ) as stream,
            ):
                while chunk := f.read(1024**2):
                    stream.write(chunk)
            counts = c.execute(
                "SELECT count(*),"
                + ",".join(f"count(nullif({x},''))" for x in cols)
                + f" FROM raw.{name}"
            ).fetchone()
            c.execute(
                "insert into audit.files values(%s,%s,%s,%s)",
                (run, s["file"], s["sha256"], counts[0]),
            )
            print(name, counts[0], flush=True)
            profile.extend(
                (name, x, counts[0], counts[0] - n) for x, n in zip(cols, counts[1:])
            )
    df = pd.DataFrame(profile, columns=["source", "field", "rows", "missing"])
    df["missing_pct"] = (df.missing * 100 / df.rows).round(4)
    return df


def build(c, z, run):
    for schema in SCHEMAS:
        c.execute(f"DROP SCHEMA IF EXISTS {schema} CASCADE")
        c.execute(f"CREATE SCHEMA {schema}")
    profile = ingest(c, z, run)
    for sql in sorted((ROOT / "sql").glob("[0-9]*.sql")):
        print(sql.name, flush=True)
        c.execute(sql.read_text(encoding="utf8"))
    checks = dict(c.execute("select * from analytics.checks").fetchall())
    if len(checks) != 12 or any(v != 0 for v in checks.values()):
        raise ValueError(checks)
    c.execute(
        "update audit.runs set status='passed',finished=clock_timestamp(),checks=%s where id=%s",
        (Jsonb({k: int(v) for k, v in checks.items()}), run),
    )
    return profile


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--rebuild",
        action="store_true",
        help="Replace all ICA schemas in the dedicated ICA database",
    )
    if not ap.parse_args().rebuild:
        ap.error("Explicit --rebuild required")
    load_dotenv(ROOT / ".env")
    z = sources()
    with psycopg.connect(autocommit=True) as c:
        if c.info.dbname != "intelligent_commerce":
            raise ValueError("Dedicated intelligent_commerce database required")
        c.execute("select pg_advisory_lock(743718)")
        if not c.execute("select to_regclass('audit.runs')").fetchone()[0]:
            if c.execute(
                "select count(*) from pg_namespace where nspname=any(%s)",
                (list(SCHEMAS) + ["audit"],),
            ).fetchone()[0]:
                raise ValueError("Existing non-ICA schemas")
            with c.transaction():
                c.execute(
                    "create schema audit; create table audit.runs(id bigint generated always as identity primary key, started timestamptz default clock_timestamp(), finished timestamptz,status text,checks jsonb); create table audit.files(run bigint references audit.runs, filename text, sha256 text, rows bigint,primary key(run,filename))"
                )
        run = c.execute(
            "insert into audit.runs(status) values('running') returning id"
        ).fetchone()[0]
        try:
            with c.transaction():
                profile = build(c, z, run)
        except Exception as exc:
            c.execute(
                "update audit.runs set status='failed',finished=clock_timestamp(), checks=%s where id=%s",
                (Jsonb({"exception": type(exc).__name__}), run),
            )
            raise
        out = ROOT / "out"
        out.mkdir(exist_ok=True)
        profile.to_csv(out / "profile.csv", index=False)
        for view in ["checks", "issues", "monthly", "summary", "states"]:
            with (
                c.cursor().copy(
                    f"copy (select * from analytics.{view} order by 1) to stdout with csv header"
                ) as stream,
                (out / f"{view}.csv").open("wb") as f,
            ):
                for chunk in stream:
                    f.write(chunk)
        print("Passed run", run)


if __name__ == "__main__":
    main()
