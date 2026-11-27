"""HW7 Part E: apply the accepted design-critique changes to the saved report.

Usage:  python scripts/partE_patch.py dashboard/hw07.pbix
The file is patched in place; a copy of the pre-Part E file is kept outside the folder
(mis3060-bi-ai/hw07_before_partE.pbix). The measures used here are in
dashboard/hw07_measures_partE.dax and must already be in the model.

Changes (see claude/design_critique.md for the reasons):
  Page 1  bar charts: field-list auto subtitles -> dynamic reading guide (Subtitle Tier/Region Split)
          waterfall: dynamic insight title (Title Bridge), subtitle without the axis meta-note
          Net Flows / Market Change / Organic Growth cards: reference labels like the Ending AUM card
  Page 2  back button: neutral fill instead of the accent blue
          line chart: value axis fits the data (no forced $0), shorter subtitle
          top-10 table: Total row off
"""

import importlib.util
import json
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("bp1", HERE / "build_page1.py")
bp1 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bp1)
lit, num, color, mexpr, props, new_id = bp1.lit, bp1.num, bp1.color, bp1.mexpr, bp1.props, bp1.new_id
INK = bp1.INK


def title_measure(v):
    t = v["visual"].get("visualContainerObjects", {}).get("title", [{}])[0].get("properties", {}).get("text", {})
    return t.get("expr", {}).get("Measure", {}).get("Property")


def card_measure(v):
    try:
        return v["visual"]["query"]["queryState"]["Data"]["projections"][0]["field"]["Measure"]["Property"]
    except (KeyError, IndexError):
        return None


def ref_label(v, measure, ref_measure, ref_title):
    """Reference label in the form Desktop saves; the title uses the same id selector."""
    objs = v["visual"].setdefault("objects", {})
    meta = f"_Measures.{measure}"
    existing = [e for e in objs.get("referenceLabel", []) if "id" in e.get("selector", {})]
    rid = existing[0]["selector"]["id"] if existing else f"field-{new_id()[:8]}-{new_id()[:4]}-{new_id()[:4]}-{new_id()[:4]}-{new_id()[:12]}"
    id_sel = {"data": [{"dataViewWildcard": {"matchingOption": 0}}], "metadata": meta, "id": rid, "order": 0}
    if ref_measure:
        objs["referenceLabel"] = [{"properties": {"value": mexpr(ref_measure)}, "selector": {"metadata": meta}},
                                  {"properties": {"value": mexpr(ref_measure)}, "selector": id_sel}]
    objs["referenceLabelTitle"] = [{"properties": {"titleText": lit(ref_title)}, "selector": {"metadata": meta}},
                                   {"properties": {"titleText": lit(ref_title)}, "selector": {"id": rid}}]


def patch(v, done):
    vis = v["visual"]
    vt = vis["visualType"]
    vco = vis.setdefault("visualContainerObjects", {})
    tm = title_measure(v)
    if vt == "barChart" and tm in ("Title Tier Split", "Title Region Split"):
        sub = "Subtitle Tier Split" if tm == "Title Tier Split" else "Subtitle Region Split"
        vco["subTitle"] = props(show=lit(True), text=mexpr(sub), fontSize=num(11))
        done.append(f"{tm}: subtitle -> [{sub}]")
    elif vt == "waterfallChart":
        vco["title"][0]["properties"]["text"] = mexpr("Title Bridge")
        vco["subTitle"] = props(show=lit(True), text=lit("$ millions. Total = this year's ending AUM."), fontSize=num(11))
        done.append("waterfall: title -> [Title Bridge], subtitle shortened")
    elif vt == "cardVisual" and card_measure(v) in ("Ending AUM", "Net Flows", "Market Change", "Organic Growth Rate") \
            and (card_measure(v) != "Ending AUM" or "referenceLabel" in vis.get("objects", {})):
        # Page 2 also has an Ending AUM card, without a reference label: leave that one alone
        m = card_measure(v)
        spec_ = {"Ending AUM": (None, "vs. prior year"),
                 "Net Flows": ("Flow Share of Growth", "of AUM growth"),
                 "Market Change": ("Market Share of Growth", "of AUM growth"),
                 "Organic Growth Rate": ("OGR Basis", "=")}[m]
        ref_label(v, m, spec_[0], spec_[1])
        done.append(f"card {m}: reference label {spec_[0] or '(kept AUM YoY %)'} titled '{spec_[1]}'")
    elif vt == "actionButton":
        objs = vis.setdefault("objects", {})
        objs["fill"] = [{"properties": {"show": lit(True), "fillColor": color("#EEF1F5")}, "selector": {"id": "default"}}]
        objs["icon"] = [{"properties": {"shapeType": lit("back"), "lineColor": color(INK)}, "selector": {"id": "default"}}]
        done.append("back button: neutral fill")
    elif vt == "lineChart":
        axis = vis["objects"]["valueAxis"][0]["properties"]
        axis.pop("start", None)
        vco["subTitle"] = props(show=lit(True), text=lit("Solid = selected year, dashed = prior year. $ millions."),
                                fontSize=num(11))
        done.append("line chart: axis fits the data, subtitle shortened")
    elif vt == "tableEx":
        vis.setdefault("objects", {})["total"] = props(totals=lit(False))
        done.append("table: Total row off")
    alt_fx(v, done)


def alt_fx(v, done):
    """The two visuals that had static alt text get fx alt text bound to a measure."""
    vt = v["visual"]["visualType"]
    measure = {"textbox": "Alt Caveat", "actionButton": "Alt Back Button"}.get(vt)
    if measure:
        vco = v["visual"].setdefault("visualContainerObjects", {})
        vco["general"] = props(altText=mexpr(measure))
        done.append(f"{vt}: alt text -> fx [{measure}]")


def main(path):
    p = Path(path)
    tmp = p.with_suffix(".tmp.pbix")
    done = []
    with zipfile.ZipFile(p) as zin, zipfile.ZipFile(tmp, "w") as zout:
        for info in zin.infolist():
            data = zin.read(info.filename)
            if info.filename == "SecurityBindings":
                continue
            if info.filename == "[Content_Types].xml":
                data = data.replace(b'<Override PartName="/SecurityBindings" ContentType="" />', b"")
            if info.filename.endswith("/visual.json"):
                v = json.loads(data.decode("utf-8-sig"))
                before = json.dumps(v, sort_keys=True)
                patch(v, done)
                if json.dumps(v, sort_keys=True) != before:
                    data = json.dumps(v, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
            zout.writestr(info, data, compress_type=info.compress_type)
    tmp.replace(p)
    print("\n".join(done))
    print(f"{len(done)} changes -> {p}")


if __name__ == "__main__":
    main(sys.argv[1])
