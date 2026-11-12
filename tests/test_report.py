import json
import re
from zipfile import ZipFile

from izev.config import ROOT


def test_report_bindings():
    report = ROOT / "report"
    tables = report / "EVisual.SemanticModel/definition/tables"
    fields = set()
    for table in tables.glob("*.tmdl"):
        source = table.read_text(encoding="utf-8-sig")
        for name in re.findall(r"^\s*(?:column|measure) (.+?)(?: =.*|$)", source, re.M):
            fields.add((table.stem, name.strip("'")))
    requests = (tables / "Requests.tmdl").read_text(encoding="utf-8-sig")
    assert 'PostgreSQL.Database(' in requests
    assert 'FROM izev.monthly' in requests
    assert {field for table, field in fields if table == "Requests"} >= {"Requests in scope", "Growth"}
    assert set(re.findall(r"^\tcolumn (.+)$", requests, re.M)) == {
        "month_start", "province", "make", "model", "vehicle_key", "powertrain", "request_count"
    }
    assert 'Binary.FromText' not in requests
    pages = report / "EVisual.Report/definition/pages"
    order = json.loads((pages / "pages.json").read_bytes())["pageOrder"]
    assert [json.loads((pages / page / "page.json").read_bytes())["displayName"]
            for page in order] == ["Overview", "Compare"]
    visuals = list(pages.rglob("visual.json"))
    assert all(any((pages / page).rglob("visual.json")) for page in order)
    for path in visuals:
        visual = json.loads(path.read_bytes())["visual"]
        for role in visual.get("query", {}).get("queryState", {}).values():
            for projection in role["projections"]:
                binding = next(iter(projection["field"].values()))
                assert (binding["Expression"]["SourceRef"]["Entity"], binding["Property"]) in fields
    with ZipFile(report / "EVisual.pbix") as package:
        assert package.testzip() is None
        assert package.getinfo("DataModel").file_size > 0
        for path in visuals:
            entry = "Report/" + path.relative_to(report / "EVisual.Report").as_posix()
            assert json.loads(package.read(entry)) == json.loads(path.read_bytes())
        assert json.loads(package.read("Report/definition/pages/pages.json").decode(
            "utf-8-sig"))["pageOrder"] == order


def test_native_buttons():
    definition = ROOT / "report/EVisual.Report/definition"
    bookmarks = {p.name.split(".")[0]: json.loads(p.read_bytes())["displayName"]
                 for p in definition.glob("bookmarks/*.bookmark.json")}
    assert sorted(bookmarks.values()) == ["Annual", "Monthly", "Reset"]
    pages = definition / "pages"
    ids = json.loads((pages / "pages.json").read_bytes())["pageOrder"]
    for page in ids:
        actions = []
        for path in (pages / page).rglob("visual.json"):
            visual = json.loads(path.read_bytes())["visual"]
            if visual["visualType"] != "actionButton":
                continue
            props = visual["visualContainerObjects"]["visualLink"][0]["properties"]
            values = {k: v["expr"]["Literal"]["Value"].strip("'") for k, v in props.items()}
            assert values["show"] == "true"
            if values["type"] == "Bookmark":
                actions.append(bookmarks[values["bookmark"]])
            else:
                assert values["type"] == "PageNavigation"
                assert values["navigationSection"] in set(ids) - {page}
                actions.append("Navigate")
        assert sorted(actions) == ["Annual", "Monthly", "Navigate", "Reset"]


def test_reset_clears_both_comparison_sides():
    report = ROOT / "report"
    definition = report / "EVisual.Report/definition"
    bookmarks = definition / "bookmarks"
    reset = next(p for p in bookmarks.glob("*.bookmark.json")
                 if json.loads(p.read_bytes())["displayName"] == "Reset")
    with ZipFile(report / "EVisual.pbix") as package:
        for state in (json.loads(reset.read_bytes()),
                      json.loads(package.read("Report/definition/bookmarks/" + reset.name))):
            sections = state["explorationState"]["sections"]
            assert not state["options"].get("suppressData")
            cleared = set()
            for page in (definition / "pages").glob("*/page.json"):
                controls = sections[page.parent.name]["visualContainers"]
                for path in page.parent.rglob("visual.json"):
                    visual = json.loads(path.read_bytes())
                    if visual["visual"]["visualType"] != "slicer":
                        continue
                    role = visual["visual"]["query"]["queryState"]["Values"]
                    key = role["projections"][0]["queryRef"]
                    if key.startswith(("LeftChoice.", "RightChoice.")):
                        name = visual["name"]
                        assert name in state["options"]["targetVisualNames"]
                        # A filter removal with an empty selector leaves the old choice active.
                        assert controls[name]["singleVisual"] == {"visualType": "slicer"}
                        cleared.add(key)
            assert cleared == {"LeftChoice.make", "LeftChoice.model",
                               "RightChoice.make", "RightChoice.model"}
