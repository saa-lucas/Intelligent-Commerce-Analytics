"""Create a self-contained evidence viewer. All inputs are aggregate CSVs."""

import csv
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]


def rows(name):
    with (root / "evidence" / f"{name}.csv").open(encoding="utf8") as f:
        return list(csv.DictReader(f))


data = {n: rows(n) for n in ("monthly", "states", "summary", "Q17")}
template = (root / "scripts" / "brief.template").read_text(encoding="utf8")
(root / "Commerce-Brief.html").write_text(
    template.replace("DATA_HERE", json.dumps(data).replace("<", "\\u003c")),
    encoding="utf8",
)
