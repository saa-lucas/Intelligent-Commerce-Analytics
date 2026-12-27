import json
import re
from decimal import Decimal

import psycopg
import pytest
from dotenv import load_dotenv

from ica import pipeline as p


@pytest.fixture(scope="module")
def db():
    load_dotenv(p.ROOT / ".env")
    with psycopg.connect(autocommit=True) as c:
        c.execute("set default_transaction_read_only = on")
        yield c


def test_pinned_sources():
    assert len(p.SPEC) == 9
    assert p.sources().exists()


def test_corrupt_archive(tmp_path, monkeypatch):
    monkeypatch.setattr(p, "DATA", tmp_path)
    with p.zipfile.ZipFile(tmp_path / "olist.zip", "w") as z:
        z.writestr(p.SPEC["customers"]["file"], b"bad")
    with pytest.raises(ValueError, match="customers"):
        p.sources()


def test_controls(db):
    checks = db.execute("select * from analytics.checks").fetchall()
    assert len(checks) == 12 and all(v == 0 for _, v in checks)


def test_snapshot(db):
    row = db.execute(
        "select orders,delivered,gmv,timed,late_count,rated,negative_count from analytics.summary"
    ).fetchone()
    assert row == (92580, 89860, Decimal("12342450.49"), 89852, 6138, 89238, 11625)


def test_rating_rule(db):
    assert not db.execute(
        "select from dw.fact_reviews r where priority=1 and exists(select from dw.fact_reviews x where x.order_id=r.order_id and x.answered>r.answered) limit 1"
    ).fetchall()


def test_missing_arrival(db):
    assert db.execute(
        "select count(*),count(late) from dw.fact_orders where delivered and arrived is null"
    ).fetchone() == (8, 0)


def test_same_day(db):
    assert (
        db.execute(
            "select count(*),sum(late) from analytics.orders where eligible and arrived::date=promised and arrived>promised"
        ).fetchone()[1]
        == 0
    )


def test_independent_gmv(db):
    assert (
        db.execute(
            "select sum(price::numeric) from raw.order_items where order_id in(select order_id from raw.orders where order_status='delivered' and left(order_purchase_timestamp,7) between '2017-01' and '2018-07')"
        ).fetchone()
        == db.execute("select sum(gmv) from analytics.bi_orders").fetchone()
    )


def test_model(db):
    root = p.ROOT / "powerbi"
    tables = {}
    for f in root.rglob("tables/*.tmdl"):
        t = f.read_text(encoding="utf-8-sig")
        cols = re.findall(r"^\s*column (\w+)", t, re.M)
        sql = re.search('Item="(bi_\\w+)"', t)[1]
        expected = [
            x.name
            for x in db.execute(
                "select * from analytics." + sql + " limit 0"
            ).description
        ]
        if f.stem == "Calendar":
            assert 'Table.AddColumn(Dates, "MonthStart", each Date.StartOfMonth(Date.From([day])), type date)' in t
            expected.append("MonthStart")
        assert cols == expected
        tables[f.stem] = cols + re.findall(r"measure '([^']+)'", t)
    assert len(tables) == 3
    for f in root.rglob("visual.json"):
        for group in json.loads(f.read_text(encoding="utf-8-sig"))["visual"]["query"][
            "queryState"
        ].values():
            for pr in group["projections"]:
                table, name = pr["queryRef"].split(".")
                assert name in tables[table]


def test_geometry():
    pages = list((p.ROOT / "powerbi").rglob("page.json"))
    assert len(pages) == 4
    for f in pages:
        page = json.loads(f.read_text(encoding="utf-8-sig"))
        boxes = []
        for visual in f.parent.rglob("visual.json"):
            pos = json.loads(visual.read_text())["position"]
            x, y = pos["x"], pos["y"]
            r, b = x + pos["width"], y + pos["height"]
            assert 0 <= x < r <= page["width"] and 0 <= y < b <= page["height"]
            assert all(r <= i or b <= j or x >= k or y >= l for i, j, k, l in boxes)
            boxes.append((x, y, r, b))


questions = re.findall(
    r"^-- Q\d+ [^\n]+\n[^;]+;", (p.ROOT / "sql/questions.sql").read_text(), re.M
)


@pytest.mark.parametrize(
    "sql", questions, ids=[f"Q{i + 1:02}" for i in range(len(questions))]
)
def test_query(db, sql):
    assert db.execute(sql).fetchone() is not None


def test_coverage():
    assert len(questions) == 20
