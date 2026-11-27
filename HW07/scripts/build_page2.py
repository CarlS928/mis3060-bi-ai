"""Add the Page 2 (Segment Detail) drill-through page to a copy of the report.

Usage:  python scripts/build_page2.py hw07.pbix hw07_partC.pbix

Copies the source .pbix entry by entry (model and Page 1 unchanged), adds a new drill-through
page on dim_client[client_tier] and appends it to pages.json. SecurityBindings is dropped,
because Desktop rejects a package whose report parts no longer match it. Desktop writes a new
one on the next save. The source file is never modified.

The measures this page uses (Segment Subtitle, Alpha Font Color, Alt Seg *) are added to the
model afterwards with scripts/apply_measures.ps1 and dashboard/hw07_measures_page2.dax.
"""

from __future__ import annotations

import importlib.util
import json
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("bp1", HERE / "build_page1.py")
bp1 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bp1)
lit, num, color, m, c, mexpr, proj, props, new_id = (bp1.lit, bp1.num, bp1.color, bp1.m, bp1.c, bp1.mexpr,
                                                      bp1.proj, bp1.props, bp1.new_id)
ACCENT, MUTED, GREY, INK = bp1.ACCENT, bp1.MUTED, bp1.GREY, bp1.INK
LIGHT = "#C9D3DE"

PAGE_ID = new_id()
VISUALS: list[dict] = []


def container(x, y, w, h, visual, alt=None, alt_static=None):
    vco = visual.setdefault("visualContainerObjects", {})
    if alt:
        vco["general"] = props(altText=mexpr(alt))
    elif alt_static:
        vco["general"] = props(altText=lit(alt_static))
    visual["drillFilterOtherVisuals"] = True
    z = len(VISUALS)
    VISUALS.append({
        "$schema": bp1.VIS_SCHEMA, "name": new_id(),
        "position": {"x": x, "y": y, "z": z * 1000, "height": h, "width": w, "tabOrder": z * 1000},
        "visual": visual,
    })


def card(x, y, w, h, measure, alt, units=None, decimals=None, ref_label=None, ref_title=None, font=28,
         label=True, align=None):
    sel = {"metadata": f"_Measures.{measure}"}
    value_props = {"fontSize": num(font), "bold": lit(True), "fontColor": color(INK)}
    if units is not None:
        value_props["labelDisplayUnits"] = num(units)
    if decimals is not None:
        value_props["labelPrecision"] = lit(int(decimals))
    if align:
        value_props["horizontalAlignment"] = lit(align)
    objects = {
        "value": [{"properties": value_props, "selector": sel}],
        "label": [{"properties": {"show": lit(label), "fontSize": num(14)}, "selector": sel}],
    }
    if ref_label:
        # The form Desktop itself saved for the Ending AUM card on Page 1
        ref_sel = {"data": [{"dataViewWildcard": {"matchingOption": 0}}], "metadata": f"_Measures.{measure}",
                   "id": f"field-{new_id()[:8]}-{new_id()[:4]}-{new_id()[:4]}-{new_id()[:4]}-{new_id()[:12]}",
                   "order": 0}
        objects["referenceLabel"] = [
            {"properties": {"value": mexpr(ref_label)}, "selector": sel},
            {"properties": {"value": mexpr(ref_label)}, "selector": ref_sel},
        ]
        if ref_title:
            objects["referenceLabelTitle"] = [{"properties": {"titleText": lit(ref_title)}, "selector": sel}]
    visual = {
        "visualType": "cardVisual",
        "query": {"queryState": {"Data": {"projections": [proj(m(measure))]}}, "sortDefinition": {"isDefaultSort": True}},
        "objects": objects,
        "visualContainerObjects": {"title": props(show=lit(False))},
    }
    container(x, y, w, h, visual, alt=alt)


def title(text, subtitle=None, size=14):
    vco = {"title": props(show=lit(True), text=lit(text), fontSize=num(size), bold=lit(True), titleWrap=lit(True))}
    vco["subTitle"] = props(show=lit(True), text=lit(subtitle), fontSize=num(11)) if subtitle else props(show=lit(False))
    return vco


def build():
    # 1 back button
    container(16, 16, 110, 80, {
        "visualType": "actionButton",
        "objects": {"icon": [{"properties": {"shapeType": lit("back"), "lineColor": color(INK)},
                              "selector": {"id": "default"}}]},
        "visualContainerObjects": {"visualLink": props(show=lit(True), type=lit("Back")),
                                   "title": props(show=lit(False))},
    }, alt_static="Back button: returns to the Growth Drivers page.")

    # 2 dynamic subtitle
    card(142, 16, 1762, 80, "Segment Subtitle", "Alt Seg Subtitle", font=22, label=False, align="left")

    # 3–7 cards
    w, gap, y = 364, 17, 112
    xs = [16 + i * (w + gap) for i in range(5)]
    card(xs[0], y, w, 150, "Ending AUM", "Alt Seg Ending AUM", units=1e9, decimals=2)
    card(xs[1], y, w, 150, "Ending Clients", "Alt Seg Clients", units=1, decimals=0)
    card(xs[2], y, w, 150, "Avg AUM per Client", "Alt Seg Avg AUM", units=1e6, decimals=2)
    card(xs[3], y, w, 150, "Fee Yield (bps)", "Alt Seg Fee Yield", units=1, decimals=1)
    card(xs[4], y, w, 150, "AUM-Weighted Alpha", "Alt Seg Alpha", units=1, decimals=2,
         ref_label="Alpha Signal", ref_title="Signal")

    # 8 AUM trend: monthly Ending AUM this year (solid accent) vs last year (dashed grey)
    container(16, 278, 760, 786, {
        "visualType": "lineChart",
        "query": {
            "queryState": {
                "Category": {"projections": [proj(c("dim_date", "month_name"), active=True)]},
                "Y": {"projections": [proj(m("Ending AUM")), proj(m("Ending AUM LY"))]},
            },
            "sortDefinition": {"sort": [{"field": c("dim_date", "month_name"), "direction": "Ascending"}],
                               "isDefaultSort": False},
        },
        "objects": {
            "dataPoint": [
                {"properties": {"fill": color(ACCENT)}, "selector": {"metadata": "_Measures.Ending AUM"}},
                {"properties": {"fill": color(GREY)}, "selector": {"metadata": "_Measures.Ending AUM LY"}},
            ],
            "lineStyles": [
                {"properties": {"strokeWidth": lit(3), "showMarker": lit(True)},
                 "selector": {"metadata": "_Measures.Ending AUM"}},
                {"properties": {"strokeWidth": lit(2), "lineStyle": lit("dashed"), "showMarker": lit(False)},
                 "selector": {"metadata": "_Measures.Ending AUM LY"}},
            ],
            "valueAxis": props(show=lit(True), start=num(0), labelDisplayUnits=num(1e6)),
            "categoryAxis": props(show=lit(True), fontSize=num(11)),
            "legend": props(show=lit(True), position=lit("Top"), fontSize=num(10)),
            "labels": props(show=lit(False)),
        },
        "visualContainerObjects": title(
            "Segment AUM by month: this year vs. last year",
            subtitle="Ending AUM at each month-end snapshot. Solid = selected year, dashed = prior year. Axis starts at $0."),
    }, alt="Alt Seg Trend")

    # 9 Top 10 clients table, TopN filter on client_id by Ending AUM
    cols = [c("dim_client", "client_id"), c("dim_client", "first_name"), c("dim_client", "last_name"),
            c("dim_advisor", "region")]
    vals = [m("Ending AUM"), m("AUM YoY %"), m("AUM-Weighted Alpha"), m("Alpha Signal")]
    topn_name = new_id()
    topn = {
        "name": topn_name, "field": c("dim_client", "client_id"), "type": "TopN",
        "filter": {
            "Version": 2,
            "From": [
                {"Name": "subquery", "Expression": {"Subquery": {"Query": {
                    "Version": 2,
                    "From": [{"Name": "d", "Entity": "dim_client", "Type": 0},
                             {"Name": "m", "Entity": "_Measures", "Type": 0}],
                    "Select": [{"Column": {"Expression": {"SourceRef": {"Source": "d"}}, "Property": "client_id"},
                                "Name": "field"}],
                    "OrderBy": [{"Direction": 2, "Expression": {"Measure": {
                        "Expression": {"SourceRef": {"Source": "m"}}, "Property": "Ending AUM"}}}],
                    "Top": 10,
                }}}, "Type": 2},
                {"Name": "d", "Entity": "dim_client", "Type": 0},
            ],
            "Where": [{"Condition": {"In": {
                "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "d"}}, "Property": "client_id"}}],
                "Table": {"SourceRef": {"Source": "subquery"}},
            }}}],
        },
    }
    alpha_sel = {"data": [{"dataViewWildcard": {"matchingOption": 1}}], "metadata": "_Measures.AUM-Weighted Alpha"}
    signal_sel = {"data": [{"dataViewWildcard": {"matchingOption": 1}}], "metadata": "_Measures.Alpha Signal"}
    container(792, 278, 1112, 786, {
        "visualType": "tableEx",
        "query": {
            "queryState": {"Values": {"projections": [proj(f) for f in cols] + [proj(f) for f in vals]}},
            "sortDefinition": {"sort": [{"field": m("Ending AUM"), "direction": "Descending"}], "isDefaultSort": False},
        },
        "objects": {
            "columnFormatting": [{"properties": {"dataBars": {
                "positiveColor": color(LIGHT), "negativeColor": color("#E8B4B2"), "axisColor": color(GREY),
                "reverseDirection": lit(False), "hideText": lit(False)}},
                "selector": {"metadata": "_Measures.Ending AUM"}}],
            # Field value rule: font colour from the Alpha Font Color measure (green / red / grey)
            "values": [
                {"properties": {"fontColor": {"solid": {"color": mexpr("Alpha Font Color")}}}, "selector": alpha_sel},
                {"properties": {"fontColor": {"solid": {"color": mexpr("Alpha Font Color")}}}, "selector": signal_sel},
            ],
            "columnHeaders": props(bold=lit(True)),
        },
        "visualContainerObjects": title(
            "Top 10 clients by ending AUM",
            subtitle="Bars = ending AUM. Alpha in green when ≥ +2% (Outperforming), red when ≤ −2% (Lagging)."),
    }, alt="Alt Seg Top10")
    VISUALS[-1]["filterConfig"] = {"filters": [topn]}

    filt = new_id()
    page = {
        "$schema": bp1.PAGE_SCHEMA, "name": PAGE_ID, "displayName": "Segment Detail",
        "displayOption": "FitToPage", "height": 1080, "width": 1920,
        "type": "Drillthrough", "visibility": "HiddenInViewMode",
        "pageBinding": {"name": new_id(), "type": "Drillthrough", "acceptsFilterContext": "Default",
                        "parameters": [{"name": new_id(), "boundFilter": filt,
                                        "fieldExpr": c("dim_client", "client_tier")}]},
        "filterConfig": {"filters": [{"name": filt, "field": c("dim_client", "client_tier"),
                                      "type": "Categorical", "howCreated": "Drillthrough"}]},
    }
    return page


def main(src: str, dst: str):
    src_p, dst_p = Path(src), Path(dst)
    if dst_p.resolve() == src_p.resolve():
        sys.exit("Refusing to overwrite the source file")
    page = build()
    prefix = f"Report/definition/pages/{PAGE_ID}/"
    with zipfile.ZipFile(src_p) as zin, zipfile.ZipFile(dst_p, "w") as zout:
        for info in zin.infolist():
            data = zin.read(info.filename)
            if info.filename == "SecurityBindings":
                continue
            if info.filename == "[Content_Types].xml":
                data = data.replace(b'<Override PartName="/SecurityBindings" ContentType="" />', b"")
            if info.filename == "Report/definition/pages/pages.json":
                pages = json.loads(data.decode("utf-8-sig"))
                pages["pageOrder"].append(PAGE_ID)
                data = json.dumps(pages, separators=(",", ":")).encode("utf-8")
            zout.writestr(info, data, compress_type=info.compress_type)
        zout.writestr(prefix + "page.json", json.dumps(page, ensure_ascii=False, separators=(",", ":")).encode("utf-8"),
                      compress_type=zipfile.ZIP_DEFLATED)
        for v in VISUALS:
            zout.writestr(f"{prefix}visuals/{v['name']}/visual.json",
                          json.dumps(v, ensure_ascii=False, separators=(",", ":")).encode("utf-8"),
                          compress_type=zipfile.ZIP_DEFLATED)
    print(f"page {PAGE_ID} 'Segment Detail' with {len(VISUALS)} visuals -> {dst_p}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
