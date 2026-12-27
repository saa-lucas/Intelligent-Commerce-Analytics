import json
from pathlib import Path


def test_report_structure():
    base = Path(__file__).resolve().parents[1] / "powerbi"

    def read(path):
        return json.loads(path.read_text(encoding="utf-8-sig"))

    report = base / read(base / "ICA.pbip")["artifacts"][0]["report"]["path"]
    model = report / read(report / "definition.pbir")["datasetReference"]["byPath"]["path"]
    read(model / "definition.pbism")
    assert (model / "definition/model.tmdl").is_file()
    definition = report / "definition"
    assert read(definition / "version.json")["version"] == "2.0.0"
    read(definition / "report.json")
    pages = definition / "pages"
    index = read(pages / "pages.json")
    assert index["activePageName"] in index["pageOrder"]
    for name in index["pageOrder"]:
        assert read(pages / name / "page.json")["name"] == name
        visuals = list((pages / name).glob("visuals/*/visual.json"))
        assert visuals
        for visual in visuals:
            assert read(visual)["name"] == visual.parent.name
