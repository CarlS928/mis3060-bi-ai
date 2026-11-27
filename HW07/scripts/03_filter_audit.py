"""HW7 Part D.4: list every report-, page- and visual-level filter, slicer state, drill-through
setting and edited interaction stored in the saved .pbix (PBIR report format).

Usage: python scripts/03_filter_audit.py dashboard/hw07.pbix
Output: reports/filter_audit.csv and a printed summary.

A filter entry with only a "field" (no "filter" condition) is the empty placeholder Power BI
creates for every field in a visual's Filters pane; it does not filter anything and is reported
as "inactive".
"""

import json
import sys
import zipfile
from pathlib import Path

import pandas as pd

HW_DIR = Path(__file__).resolve().parents[1]
OUT = HW_DIR / "reports" / "filter_audit.csv"


def field_name(f):
    for kind in ("Column", "Measure", "Aggregation"):
        if kind in f:
            inner = f[kind]
            if kind == "Aggregation":
                inner = inner["Expression"]["Column"]
            return f'{inner["Expression"]["SourceRef"].get("Entity", "?")}[{inner["Property"]}]'
    return json.dumps(f)[:80]


def describe(flt):
    """Short text for a filter condition."""
    cond = json.dumps(flt.get("filter", {}))
    if flt.get("type") == "TopN":
        top = flt["filter"]["From"][0]["Expression"]["Subquery"]["Query"]
        by = top["OrderBy"][0]["Expression"]["Measure"]["Property"]
        return f"Top {top['Top']} by [{by}]"
    vals = []
    for w in flt.get("filter", {}).get("Where", []):
        c = w["Condition"]
        if "In" in c and "Values" in c["In"]:
            vals += [v[0]["Literal"]["Value"] for v in c["In"]["Values"]]
        elif "Not" in c:
            vals.append("NOT " + json.dumps(c["Not"])[:60])
        else:
            vals.append(json.dumps(c)[:80])
    return ", ".join(vals) if vals else cond[:80]


def main(path):
    z = zipfile.ZipFile(path)
    read = lambda n: json.loads(z.read(n).decode("utf-8-sig"))
    pages_meta = read("Report/definition/pages/pages.json")
    report = read("Report/definition/report.json")
    out = []

    for f in report.get("filterConfig", {}).get("filters", []):
        out.append({"page": "(report)", "level": "report", "visual": "", "item": field_name(f["field"]),
                    "detail": describe(f) if "filter" in f else "inactive (no condition)",
                    "active": "filter" in f})

    for pid in pages_meta["pageOrder"]:
        page = read(f"Report/definition/pages/{pid}/page.json")
        pname = page["displayName"]
        names = {}
        visuals = [n for n in z.namelist() if n.startswith(f"Report/definition/pages/{pid}/visuals/")
                   and n.endswith("visual.json")]
        vdocs = [read(n) for n in visuals]
        for v in vdocs:
            vis = v.get("visual", {})
            title = vis.get("visualContainerObjects", {}).get("title", [{}])[0].get("properties", {}).get("text", {})
            t = title.get("expr", {}).get("Literal", {}).get("Value", "").strip("'")
            if not t and "Measure" in title.get("expr", {}):
                t = "title = [" + title["expr"]["Measure"]["Property"] + "]"
            fields = [p["nativeQueryRef"] for st in vis.get("query", {}).get("queryState", {}).values()
                      for p in st.get("projections", [])]
            names[v["name"]] = f'{vis.get("visualType")} ({t or ", ".join(fields[:2])})'

        if page.get("type") == "Drillthrough":
            pb = page.get("pageBinding", {})
            for prm in pb.get("parameters", []):
                out.append({"page": pname, "level": "drill-through", "visual": "",
                            "item": field_name(prm["fieldExpr"]),
                            "detail": f"page binding, filter context = {pb.get('acceptsFilterContext', 'Default')}",
                            "active": True})
        for f in page.get("filterConfig", {}).get("filters", []):
            how = f.get("howCreated", "")
            out.append({"page": pname, "level": "page" + (f" ({how})" if how else ""), "visual": "",
                        "item": field_name(f["field"]),
                        "detail": describe(f) if "filter" in f else (
                            "set by the drill-through action" if how == "Drillthrough" else "inactive (no condition)"),
                        "active": "filter" in f or how == "Drillthrough"})
        for v in vdocs:
            vis = v.get("visual", {})
            if vis.get("visualType") == "slicer" or "Slicer" in vis.get("visualType", ""):
                sel = vis.get("objects", {}).get("general", [{}])[0].get("properties", {}).get("filter")
                out.append({"page": pname, "level": "slicer", "visual": names[v["name"]],
                            "item": ", ".join(p["queryRef"] for st in vis["query"]["queryState"].values()
                                              for p in st["projections"]),
                            "detail": "saved selection: " + describe(sel) if sel else "no selection (All)",
                            "active": bool(sel)})
            for f in v.get("filterConfig", {}).get("filters", []):
                out.append({"page": pname, "level": "visual", "visual": names[v["name"]],
                            "item": field_name(f["field"]),
                            "detail": describe(f) if "filter" in f else "inactive (no condition)",
                            "active": "filter" in f})
        for it in page.get("visualInteractions", []):
            out.append({"page": pname, "level": "interaction",
                        "visual": f'{names.get(it["source"], it["source"])} -> {names.get(it["target"], it["target"])}',
                        "item": "", "detail": it["type"], "active": True})

    df = pd.DataFrame(out)
    df.to_csv(OUT, index=False)
    pd.set_option("display.width", 250, "display.max_colwidth", 90)
    print(df[df["active"]].to_string(index=False))
    print(f"\n{len(df)} entries ({int(df['active'].sum())} active) -> reports/{OUT.name}")


if __name__ == "__main__":
    main(sys.argv[1])
