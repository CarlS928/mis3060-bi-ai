"""Write the Page 1 (Growth Drivers) visuals into a copy of the report.

Usage:  python scripts/build_page1.py ICE12.pbix hw07.pbix

Reads the source .pbix (PBIR report format), copies every entry unchanged, and replaces
the first page with the Growth Drivers layout from dashboard/page1_build_guide.md.
The model (DataModel) is copied byte-for-byte; all measures must already exist in it.
The source file is never modified.
"""

from __future__ import annotations

import json
import secrets
import sys
import zipfile
from pathlib import Path

PAGE_ID = "fbe5bd7900cd0c755648"
VIS_SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.14.0/schema.json"
PAGE_SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.1.0/schema.json"

ACCENT, MUTED, GREY, INK, NOTE_BG, RED = "#1F5FAD", "#A7B4C2", "#555555", "#222222", "#FFF8E6", "#C0504D"


# ------------------------------------------------------------------ expression helpers
def lit(value) -> dict:
    """Literal in Power BI's query-expression syntax: strings quoted, numbers suffixed."""
    if isinstance(value, bool):
        v = "true" if value else "false"
    elif isinstance(value, int):
        v = f"{value}L"
    elif isinstance(value, float):
        v = f"{value:g}D"
    else:
        v = "'" + str(value).replace("'", "''") + "'"
    return {"expr": {"Literal": {"Value": v}}}


def num(value: float) -> dict:  # D-suffixed number (sizes, display units)
    return {"expr": {"Literal": {"Value": f"{value:g}D"}}}


def color(hex_: str) -> dict:
    return {"solid": {"color": lit(hex_)}}


def m(name: str) -> dict:
    return {"Measure": {"Expression": {"SourceRef": {"Entity": "_Measures"}}, "Property": name}}


def c(table: str, column: str) -> dict:
    return {"Column": {"Expression": {"SourceRef": {"Entity": table}}, "Property": column}}


def mexpr(name: str) -> dict:  # a property bound to a measure (fx → Field value)
    return {"expr": m(name)}


def proj(field: dict, active: bool = False) -> dict:
    kind = "Measure" if "Measure" in field else "Column"
    ent = field[kind]["Expression"]["SourceRef"]["Entity"]
    prop = field[kind]["Property"]
    p = {"field": field, "queryRef": f"{ent}.{prop}", "nativeQueryRef": prop}
    if active:
        p["active"] = True
    return p


def props(**kw) -> list:
    return [{"properties": kw}]


def new_id() -> str:
    return secrets.token_hex(10)


# ------------------------------------------------------------------ visual builders
VISUALS: list[dict] = []
NAMES: dict[str, str] = {}


def container(key, x, y, w, h, visual, alt=None, alt_static=None):
    name = new_id()
    NAMES[key] = name
    vco = visual.setdefault("visualContainerObjects", {})
    if alt:
        vco["general"] = props(altText=mexpr(alt))
    elif alt_static:
        vco["general"] = props(altText=lit(alt_static))
    visual["drillFilterOtherVisuals"] = True
    z = len(VISUALS)
    VISUALS.append({
        "$schema": VIS_SCHEMA,
        "name": name,
        "position": {"x": x, "y": y, "z": z * 1000, "height": h, "width": w, "tabOrder": z * 1000},
        "visual": visual,
    })


def card(key, x, y, w, h, measure, alt, units=None, decimals=None, ref_label=None, font=30, label=True,
         align=None, bold=True):
    value_props = {"fontSize": num(font), "bold": lit(bold), "fontColor": color(INK)}
    if units is not None:
        value_props["labelDisplayUnits"] = num(units)
    if decimals is not None:
        value_props["labelPrecision"] = lit(int(decimals))
    if align:
        value_props["horizontalAlignment"] = lit(align)
    sel = {"metadata": f"_Measures.{measure}"}
    objects = {
        "value": [{"properties": value_props, "selector": sel}],
        "label": [{"properties": {"show": lit(label), "fontSize": num(14)}, "selector": sel}],
    }
    if ref_label:
        objects["referenceLabel"] = [{"properties": {"value": mexpr(ref_label)}, "selector": sel}]
        objects["referenceLabelTitle"] = [{"properties": {"titleText": lit("vs. prior year")}, "selector": sel}]
    visual = {
        "visualType": "cardVisual",
        "query": {"queryState": {"Data": {"projections": [proj(m(measure))]}}, "sortDefinition": {"isDefaultSort": True}},
        "objects": objects,
        "visualContainerObjects": {"title": props(show=lit(False))},
    }
    container(key, x, y, w, h, visual, alt=alt)


def slicer(key, x, y, w, h, table, column, title, alt, single=False, saved=None):
    objects = {
        "data": props(mode=lit("Dropdown")),
        "header": props(show=lit(True), text=lit(title), fontSize=num(12)),
    }
    if single:
        objects["selection"] = props(strictSingleSelect=lit(True))
    if saved is not None:
        objects["general"] = props(filter={"filter": {
            "Version": 2,
            "From": [{"Name": "s", "Entity": table, "Type": 0}],
            "Where": [{"Condition": {"In": {
                "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "s"}}, "Property": column}}],
                "Values": [[{"Literal": {"Value": f"{saved}L" if isinstance(saved, int) else f"'{saved}'"}}]],
            }}}],
        }})
    visual = {
        "visualType": "slicer",
        "query": {"queryState": {"Values": {"projections": [proj(c(table, column), active=True)]}}},
        "objects": objects,
    }
    container(key, x, y, w, h, visual, alt=alt)


def title_block(text_or_measure, is_measure, subtitle=None, size=16):
    vco = {"title": props(show=lit(True), text=mexpr(text_or_measure) if is_measure else lit(text_or_measure),
                          fontSize=num(size), bold=lit(True), fontColor=color(INK), titleWrap=lit(True))}
    if subtitle:
        vco["subTitle"] = props(show=lit(True), text=lit(subtitle), fontSize=num(11))
    else:  # otherwise Power BI shows an auto subtitle listing every field name
        vco["subTitle"] = props(show=lit(False))
    return vco


def split_bar(key, x, y, w, h, table, column, title_measure, alt):
    series = ["Net Flows", "Market Change"]
    visual = {
        "visualType": "barChart",  # stacked bar
        "query": {
            "queryState": {
                "Category": {"projections": [proj(c(table, column), active=True)]},
                "Y": {"projections": [proj(m(s)) for s in series]},
                "Tooltips": {"projections": [proj(m("AUM Change")), proj(m("Flow Share of Growth")),
                                             proj(m("Organic Growth Rate"))]},
            },
            "sortDefinition": {"sort": [{"field": m("AUM Change"), "direction": "Descending"}], "isDefaultSort": False},
        },
        "objects": {
            "dataPoint": [
                {"properties": {"fill": color(MUTED)}, "selector": {"metadata": "_Measures.Net Flows"}},
                {"properties": {"fill": color(ACCENT)}, "selector": {"metadata": "_Measures.Market Change"}},
            ],
            # Labels on the Market Change segment and the bar total. The Net Flows segment is too thin
            # for a label (it collided with the axis); its value is in the tooltip and the alt text.
            "labels": [
                {"properties": {"show": lit(True), "labelDisplayUnits": num(1e6), "labelPrecision": lit(0),
                                "fontSize": num(10)}},
                {"properties": {"show": lit(False)}, "selector": {"metadata": "_Measures.Net Flows"}},
            ],
            "totals": props(show=lit(True), labelDisplayUnits=num(1e6), labelPrecision=lit(0), fontSize=num(10)),
            "legend": props(show=lit(True), position=lit("Top"), fontSize=num(10)),
            "valueAxis": props(show=lit(True), start=num(0), labelDisplayUnits=num(1e6), gridlineShow=lit(True)),
            "categoryAxis": props(show=lit(True), fontSize=num(11)),
        },
        "visualContainerObjects": title_block(title_measure, True, size=14),
    }
    container(key, x, y, w, h, visual, alt=alt)


def build():
    # 1 title, 2–3 slicers
    card("title", 16, 16, 1190, 100, "Title Growth Drivers", "Alt Title", font=22, label=False, align="left")
    slicer("year", 1222, 16, 330, 100, "dim_date", "year", "Year", "Alt Slicer Year", single=True, saved=2024)
    slicer("risk", 1568, 16, 336, 100, "dim_client", "risk_profile", "Risk profile", "Alt Slicer Risk")

    # 4–7 KPI cards
    card("c_aum", 16, 132, 460, 150, "Ending AUM", "Alt Card Ending AUM", units=1e9, decimals=2, ref_label="AUM YoY %")
    card("c_flow", 492, 132, 460, 150, "Net Flows", "Alt Card Net Flows", units=1e6, decimals=2)
    card("c_mkt", 968, 132, 460, 150, "Market Change", "Alt Card Market Change", units=1e9, decimals=2)
    card("c_ogr", 1444, 132, 460, 150, "Organic Growth Rate", "Alt Card Organic Growth", units=1, decimals=2)

    # 8 waterfall
    visual = {
        "visualType": "waterfallChart",
        "query": {
            "queryState": {
                "Category": {"projections": [proj(c("Bridge", "Step"), active=True)]},
                "Y": {"projections": [proj(m("Bridge Value"))]},
                "Tooltips": {"projections": [proj(m("Ending AUM LY")), proj(m("Ending AUM"))]},
            },
            "sortDefinition": {"sort": [{"field": c("Bridge", "Step"), "direction": "Ascending"}], "isDefaultSort": False},
        },
        "objects": {
            "sentimentColors": props(increaseFill=color(ACCENT), decreaseFill=color(RED), totalFill=color(GREY)),
            "labels": props(show=lit(True), labelDisplayUnits=num(1e6), labelPrecision=lit(0), fontSize=num(11)),
            "valueAxis": props(show=lit(True), start=num(0), labelDisplayUnits=num(1e6)),
            "categoryAxis": props(show=lit(True), fontSize=num(11)),
            "legend": props(show=lit(False)),
        },
        "visualContainerObjects": title_block(
            "AUM bridge: last year's AUM + net flows + market change = this year's AUM", False,
            subtitle="$ millions. Total = Ending AUM. Axis starts at $0, so the small net-flows step is drawn to scale.",
            size=14),
    }
    container("waterfall", 16, 298, 820, 680, visual, alt="Alt Waterfall")

    # 9–10 stacked bars
    split_bar("tier", 852, 298, 1052, 332, "dim_client", "client_tier", "Title Tier Split", "Alt Tier Split")
    split_bar("region", 852, 646, 1052, 332, "dim_advisor", "region", "Title Region Split", "Alt Region Split")

    # 11 caveat text box
    style = {"fontSize": "11pt", "color": GREY}
    caveat = {
        "visualType": "textbox",
        "objects": {
            "general": [{"properties": {"paragraphs": [{"textRuns": [
                {"value": "About Market Change. ", "textStyle": {**style, "fontWeight": "bold"}},
                {"value": "Market Change = (Ending AUM − Ending AUM LY) − Net Flows: the part of the year's AUM change "
                          "not explained by net new money. It includes investment performance and fees, dividends and "
                          "other cash effects, so it is not pure market return. In 2021–2023 it also absorbs AUM from "
                          "clients who joined or left without a matching deposit or withdrawal record; 2024 had no "
                          "joiners or leavers.", "textStyle": style},
            ]}]}}],
        },
        "visualContainerObjects": {"background": props(show=lit(True), color=color(NOTE_BG), transparency=num(0))},
    }
    container("caveat", 16, 994, 1888, 70, caveat, alt_static=(
        "Note explaining that Market Change is total AUM change minus net flows, includes fees and other cash "
        "effects, and in 2021 to 2023 also includes AUM from clients who joined or left."))

    # Edited interactions: bar charts filter (not highlight) each other, the waterfall, cards and title
    targets = ["title", "c_aum", "c_flow", "c_mkt", "c_ogr", "waterfall"]
    interactions = []
    for src, other in (("tier", "region"), ("region", "tier")):
        for t in targets + [other]:
            interactions.append({"source": NAMES[src], "target": NAMES[t], "type": "DataFilter"})

    page = {
        "$schema": PAGE_SCHEMA, "name": PAGE_ID, "displayName": "Growth Drivers",
        "displayOption": "FitToPage", "height": 1080, "width": 1920,
        "visualInteractions": interactions,
    }
    return page


def main(src: str, dst: str):
    src_p, dst_p = Path(src), Path(dst)
    if dst_p.resolve() == src_p.resolve():
        sys.exit("Refusing to overwrite the source file")
    page = build()
    prefix = f"Report/definition/pages/{PAGE_ID}/"
    with zipfile.ZipFile(src_p) as zin, zipfile.ZipFile(dst_p, "w") as zout:
        if any(n.startswith(prefix + "visuals/") for n in zin.namelist()):
            sys.exit("Source page already has visuals; refusing to overwrite them")
        for info in zin.infolist():
            data = zin.read(info.filename)
            # SecurityBindings holds an integrity binding over the report parts; any edited part makes
            # Desktop reject the file as "corrupted". Drop it (Desktop writes a new one on save).
            if info.filename == "SecurityBindings":
                continue
            if info.filename == "[Content_Types].xml":
                data = data.replace(b'<Override PartName="/SecurityBindings" ContentType="" />', b"")
            if info.filename == prefix + "page.json":
                data = json.dumps(page, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
            zout.writestr(info, data, compress_type=info.compress_type)
        for v in VISUALS:
            zout.writestr(f"{prefix}visuals/{v['name']}/visual.json",
                          json.dumps(v, ensure_ascii=False, separators=(",", ":")).encode("utf-8"),
                          compress_type=zipfile.ZIP_DEFLATED)
    print(f"{len(VISUALS)} visuals, {len(page['visualInteractions'])} edited interactions -> {dst_p}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
