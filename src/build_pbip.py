"""Step 6: generate the Power BI Project (PBIP: TMDL semantic model + PBIR report) from code.

Model: one fact per source (NEET, Labour, Low Income, IYS), a Housing Context table with
no relationships (national figures from different measures), and one shared dimension,
Geography, joined one-to-many to each fact. Every rate is returned by an explicit measure
that yields BLANK unless exactly one published row is in context, so rates are never summed
or averaged across ages, genders, lines or provinces.

Power Query cannot resolve paths relative to the .pbip, so all CSVs are read through one
text parameter, DataFolder, set to <repo>/data/processed/ on each run.
"""
import csv
import json
import shutil
import uuid
from pathlib import Path

from config import CA_COLOR, INK, INK2, METRICS_JSON, META_DIR, NL_COLOR, OTHER_COLOR, POWERBI_DIR, PROCESSED_DIR

NAME = "YouthWellbeingNL"
SM = POWERBI_DIR / f"{NAME}.SemanticModel"
RP = POWERBI_DIR / f"{NAME}.Report"
SCHEMA = "https://developer.microsoft.com/json-schemas/fabric"
VC = f"{SCHEMA}/item/report/definition/visualContainer/2.6.0/schema.json"
PAGE = f"{SCHEMA}/item/report/definition/page/2.1.0/schema.json"
BASE_THEME = "CY24SU10"
BASE_THEME_SRC = Path(r"C:\Program Files\Microsoft Power BI Desktop\bin\WebView2Resources"
                      r"\minerva\sharedresources\BaseThemes") / f"{BASE_THEME}.json"
NS = uuid.UUID("3b8a51f4-0c1e-4a57-9a0e-6f2d7c1b9e42")
TITLE_INK = "#1F3A5F"
CA_BAR = "#eb6834"  # Canada is orange everywhere (lines and bars)
ATL_COLORS = {"Newfoundland and Labrador": NL_COLOR, "Canada": "#eb6834", "Prince Edward Island": "#1baf7a",
              "Nova Scotia": "#eda100", "New Brunswick": "#e87ba4"}

NEET_ALL = "Sub-total, not in employment, education or training (NEET)"
EDU_ALL = "Total, all education levels"
NL, CA = "Newfoundland and Labrador", "Canada"
ATL5 = [NL, "Prince Edward Island", "Nova Scotia", "New Brunswick", CA]


def tag(*parts):
    return str(uuid.uuid5(NS, "/".join(parts)))


def q(name):
    return f"'{name}'" if any(ch in name for ch in " %()-/&.+") or name[0].isdigit() else name


# --------------------------------------------------------------------------------------
# Semantic model
# --------------------------------------------------------------------------------------
TYPE_M = {"string": "type text", "int64": "Int64.Type", "double": "type number"}

S, I, F = "string", "int64", "double"
TABLES = {
    "Geography": dict(file="dim_geography.csv", cols=[
        ("geo", S, {"sort": "geo_sort"}), ("geo_code", S, {"sort": "geo_sort"}), ("is_atlantic", I, {}),
        ("geo_group", S, {}), ("geo_sort", I, {})]),
    "NEET": dict(file="fact_neet.csv", cols=[
        ("year", I, {}), ("geo", S, {}), ("education", S, {}), ("lfs_status", S, {}), ("age_group", S, {}),
        ("gender", S, {}), ("value_pct", F, {"fmt": "0"}), ("value_status", S, {}), ("vector", S, {}),
        ("standard_error", F, {"fmt": "0.0"}), ("is_neet_total", I, {}), ("reference_period", S, {}),
        ("source_id", S, {})]),
    "Labour": dict(file="fact_labour.csv", cols=[
        ("year", I, {}), ("geo", S, {}), ("age_group", S, {}), ("gender", S, {}), ("characteristic", S, {}),
        ("indicator_id", S, {}), ("value", F, {"fmt": "0.0"}), ("unit", S, {}), ("value_status", S, {}),
        ("vector", S, {}), ("source_id", S, {})]),
    "Low Income": dict(file="fact_low_income.csv", cols=[
        ("year", I, {}), ("geo", S, {}), ("person_group", S, {}), ("income_line", S, {}),
        ("value_pct", F, {"fmt": "0.0"}), ("value_status", S, {}), ("quality_flag", S, {}), ("vector", S, {}),
        ("persons", F, {"fmt": "#,0"}), ("quality_label", S, {}), ("line_short", S, {}), ("source_id", S, {})]),
    "IYS": dict(file="fact_iys.csv", cols=[
        ("geo", S, {}), ("fiscal_year", S, {"sort": "fiscal_year_start"}), ("breakdown", S, {}),
        ("breakdown_value", S, {}), ("rate_per_100k", F, {"fmt": "#,0"}), ("coverage", S, {}),
        ("youth_served", F, {"fmt": "#,0"}), ("youth_population", F, {"fmt": "#,0"}), ("visits", F, {"fmt": "#,0"}),
        ("sites", F, {"fmt": "#,0"}), ("numerator_status", S, {}), ("fiscal_year_start", I, {}),
        ("value_status", S, {}), ("source_id", S, {})]),
    "Housing Context": dict(file="context_housing.csv", cols=[
        ("measure_id", S, {}), ("source_id", S, {}), ("measure", S, {}), ("geography", S, {}), ("period", S, {}),
        ("age_group", S, {}), ("value", F, {"fmt": "#,0.0"}), ("unit", S, {}), ("location_in_source", S, {})]),
    "Findings": dict(file="findings.csv", cols=[
        ("id", S, {}), ("title", S, {}), ("text", S, {}), ("source", S, {}), ("filters", S, {}),
        ("calculation", S, {}), ("caveat", S, {}), ("follow_up", S, {})]),
    "Sources": dict(file="sources.csv", cols=[
        ("source_id", S, {}), ("provider", S, {}), ("table_id", S, {}), ("title", S, {}), ("landing_url", S, {}),
        ("retrieved_utc", S, {}), ("status", S, {}), ("licence", S, {})]),
}
RELATIONSHIPS = [(t, "geo", "Geography", "geo") for t in ("NEET", "Labour", "Low Income", "IYS")]


def one(table, col, fmt):
    """Value of a single published row; BLANK when the context holds 0 or several rows."""
    return f"IF(COUNTROWS({q(table)}) = 1, MAX({q(table)}[{col}]))", fmt


def family(prefix, table, col, base, fmt, period_col="year", period_label='"Jan-Mar " & y', gap_fmt="+0.0;-0.0;0.0",
           gap_unit=" pts"):
    """Selected value, latest value, Canada benchmark, gaps and changes for one fact."""
    t = q(table)
    m = [
        (f"{prefix} Latest Period", f"CALCULATE(MAX({t}[{period_col}]), NOT ISBLANK({t}[{col}]))", "0"),
        (f"{prefix} Latest", f"\nVAR y = [{prefix} Latest Period]\nRETURN CALCULATE([{base}], {t}[{period_col}] = y)", fmt),
        (f"{prefix} Canada", f'CALCULATE([{base}], REMOVEFILTERS(Geography), Geography[geo] = "Canada")', fmt),
        (f"{prefix} Latest Canada", f"\nVAR y = [{prefix} Latest Period]\nRETURN CALCULATE([{base}], REMOVEFILTERS(Geography), "
                                    f'Geography[geo] = "Canada", {t}[{period_col}] = y)', fmt),
        (f"{prefix} Gap vs Canada (pts)", f"\nVAR a = [{base}]\nVAR b = [{prefix} Canada]\n"
                                          "RETURN IF(NOT ISBLANK(a) && NOT ISBLANK(b), a - b)", gap_fmt),
        (f"{prefix} Latest Gap (pts)", f"\nVAR a = [{prefix} Latest]\nVAR b = [{prefix} Latest Canada]\n"
                                       "RETURN IF(NOT ISBLANK(a) && NOT ISBLANK(b), a - b)", gap_fmt),
        (f"{prefix} Prior Period", f"\nVAR y = SELECTEDVALUE({t}[{period_col}])\n"
                                   f"RETURN IF(NOT ISBLANK(y), CALCULATE([{base}], {t}[{period_col}] = y - 1))", fmt),
        (f"{prefix} Change vs Prior (pts)", f"\nVAR a = [{base}]\nVAR b = [{prefix} Prior Period]\n"
                                            "RETURN IF(NOT ISBLANK(a) && NOT ISBLANK(b), a - b)", gap_fmt),
        (f"{prefix} Card Note", f"\nVAR y = [{prefix} Latest Period]\nVAR ca = [{prefix} Latest Canada]\nVAR g = [{prefix} Latest Gap (pts)]\n"
                                f'RETURN IF(NOT ISBLANK(ca), "Canada " & FORMAT(ca, "{fmt}") & " | gap " & FORMAT(g, "{gap_fmt}") & "{gap_unit} | " & {period_label})',
         None),
    ]
    return m


def measures():
    M = [
        ("NEET %",) + one("NEET", "value_pct", "0"),
        ("NEET Std Error",) + one("NEET", "standard_error", "0.0"),
        ("NEET 95% Margin", "1.96 * [NEET Std Error]", "0.0"),
        ("NEET 2019 %", "CALCULATE([NEET %], NEET[year] = 2019)", "0"),
        ("NEET Change since 2019 (pts)", "\nVAR a = [NEET Latest]\nVAR b = [NEET 2019 %]\n"
                                         "RETURN IF(NOT ISBLANK(a) && NOT ISBLANK(b), a - b)", "+0;-0;0"),
        ("NEET Gap Significant", "\nVAR a = [NEET %]\nVAR b = [NEET Canada]\n"
                                 "VAR sa = [NEET Std Error]\n"
                                 'VAR sb = CALCULATE([NEET Std Error], REMOVEFILTERS(Geography), Geography[geo] = "Canada")\n'
                                 "RETURN IF(NOT ISBLANK(a) && NOT ISBLANK(b) && NOT ISBLANK(sa) && NOT ISBLANK(sb),\n"
                                 '    IF(ABS(a - b) > 1.96 * SQRT(sa ^ 2 + sb ^ 2), "Yes (95%)", "No"))', None),
        ("Labour Rate",) + one("Labour", "value", "0.0"),
        ("Labour Rate 2019", "CALCULATE([Labour Rate], Labour[year] = 2019)", "0.0"),
        ("Low Income %",) + one("Low Income", "value_pct", "0.0"),
        ("Low Income Quality Flag", "IF(COUNTROWS('Low Income') = 1, MAX('Low Income'[quality_flag]))", None),
        ("IYS Rate per 100k",) + one("IYS", "rate_per_100k", "#,0"),
        ("IYS Youth Served",) + one("IYS", "youth_served", "#,0"),
        ("IYS Visits",) + one("IYS", "visits", "#,0"),
        ("IYS Coverage", "IF(COUNTROWS(IYS) = 1, MAX(IYS[coverage]))", None),
        ("IYS Sites", "IF(COUNTROWS(IYS) = 1, MAX(IYS[sites]))", "#,0"),
        ("Context Value",) + one("Housing Context", "value", "#,0.0"),
    ]
    M += family("NEET", "NEET", "value_pct", "NEET %", "0", gap_fmt="+0;-0;0")
    M += family("Labour", "Labour", "value", "Labour Rate", "0.0", period_label='FORMAT(y, "0") & " annual average"')
    M += family("Low Income", "Low Income", "value_pct", "Low Income %", "0.0", period_label='FORMAT(y, "0")')
    M += family("IYS", "IYS", "rate_per_100k", "IYS Rate per 100k", "#,0", period_col="fiscal_year_start",
                period_label='"fiscal " & FORMAT(y, "0") & "-" & FORMAT(y + 1, "0")', gap_fmt="+#,0;-#,0;0",
                gap_unit=" per 100k")
    M += [
        ("IYS Latest Youth Served", "\nVAR y = [IYS Latest Period]\nRETURN CALCULATE([IYS Youth Served], IYS[fiscal_year_start] = y)", "#,0"),
        ("Low Income Latest Flag", "\nVAR y = [Low Income Latest Period]\n"
                                   "RETURN CALCULATE([Low Income Quality Flag], 'Low Income'[year] = y)", None),
    ]
    return M


def tmdl_table(name, spec):
    L = [f"table {q(name)}", f"\tlineageTag: {tag('t', name)}", ""]
    for col, dt, o in spec["cols"]:
        L += [f"\tcolumn {q(col)}", f"\t\tdataType: {dt}"]
        if o.get("fmt"):
            L.append(f"\t\tformatString: {o['fmt']}")
        L += [f"\t\tlineageTag: {tag('c', name, col)}", "\t\tsummarizeBy: none", f"\t\tsourceColumn: {col}"]
        if o.get("sort"):
            L.append(f"\t\tsortByColumn: {q(o['sort'])}")
        L += ["", "\t\tannotation SummarizationSetBy = User", ""]
    types = ", ".join(f'{{"{c}", {TYPE_M[dt]}}}' for c, dt, _ in spec["cols"])
    m = [
        "let",
        f'    Source = Csv.Document(File.Contents(DataFolder & "{spec["file"]}"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),',
        "    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),",
        f"    Selected = Table.SelectColumns(Promoted, {{{', '.join(chr(34) + c + chr(34) for c, _, _ in spec['cols'])}}}),",
        "    Blanks = Table.ReplaceValue(Selected, \"\", null, Replacer.ReplaceValue, Table.ColumnNames(Selected)),",
        f'    Typed = Table.TransformColumnTypes(Blanks, {{{types}}}, "en-US")',
        "in",
        "    Typed",
    ]
    L += [f"\tpartition {q(name)} = m", "\t\tmode: import", "\t\tsource ="]
    L += ["\t\t\t\t" + x for x in m]
    L += ["", "\tannotation PBI_ResultType = Table", ""]
    return "\n".join(L)


def tmdl_measures(ms):
    L = ["table Metrics", f"\tlineageTag: {tag('t', 'Metrics')}", ""]
    for name, dax, fmt in ms:
        if dax.startswith("\n"):
            L.append(f"\tmeasure {q(name)} =")
            L += ["\t\t\t" + x for x in dax.strip("\n").split("\n")]
        else:
            L.append(f"\tmeasure {q(name)} = {dax}")
        if fmt:
            L.append(f"\t\tformatString: {fmt}")
        L += [f"\t\tlineageTag: {tag('m', name)}", ""]
    L += ["\tcolumn Placeholder", "\t\tdataType: string", "\t\tisHidden",
          f"\t\tlineageTag: {tag('c', 'Metrics', 'Placeholder')}", "\t\tsummarizeBy: none",
          "\t\tsourceColumn: Placeholder", "", "\t\tannotation SummarizationSetBy = Automatic", "",
          "\tpartition Metrics = m", "\t\tmode: import", "\t\tsource =",
          '\t\t\t\t#table(type table [Placeholder = text], {})', "",
          "\tannotation PBI_ResultType = Table", ""]
    return "\n".join(L)


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def jwrite(path, obj):
    write(path, json.dumps(obj, indent=2) + "\n")


def support_tables(metrics):
    with open(PROCESSED_DIR / "findings.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["id", "title", "text", "source", "filters", "calculation", "caveat", "follow_up"])
        w.writeheader()
        w.writerows(metrics["findings"])
    with open(META_DIR / "source_manifest.csv", encoding="utf-8") as fh:
        rows = [{k: r[k] for k in ("source_id", "provider", "table_id", "title", "landing_url", "retrieved_utc",
                                   "status", "licence")} for r in csv.DictReader(fh)]
    with open(PROCESSED_DIR / "sources.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def build_model():
    ms = measures()
    d = SM / "definition"
    if d.exists():
        shutil.rmtree(d)
    data_folder = str(PROCESSED_DIR.resolve()) + "\\"
    write(d / "database.tmdl", "database\n\tcompatibilityLevel: 1600\n")
    order = list(TABLES) + ["Metrics"]
    write(d / "model.tmdl", "\n".join([
        "model Model", "\tculture: en-US", "\tdefaultPowerBIDataSourceVersion: powerBI_V3",
        "\tsourceQueryCulture: en-US", "\tdataAccessOptions", "\t\tlegacyRedirects", "\t\treturnErrorValuesAsNull", "",
        f"annotation PBI_QueryOrder = {json.dumps(['DataFolder'] + order)}", "",
        "annotation __PBI_TimeIntelligenceEnabled = 0", "",
    ] + [f"ref table {q(t)}" for t in order]) + "\n")
    write(d / "expressions.tmdl", "\n".join([
        f'expression DataFolder = "{data_folder}" meta [IsParameterQuery = true, Type = "Text", IsParameterQueryRequired = true]',
        f"\tlineageTag: {tag('e', 'DataFolder')}", "", "\tannotation PBI_ResultType = Text", ""]))
    for name, spec in TABLES.items():
        write(d / "tables" / f"{name}.tmdl", tmdl_table(name, spec))
    write(d / "tables" / "Metrics.tmdl", tmdl_measures(ms))
    rel = []
    for ft, fc, tt, tc in RELATIONSHIPS:
        rel += [f"relationship {tag('r', ft, fc, tt, tc)}", f"\tfromColumn: {q(ft)}.{q(fc)}",
                f"\ttoColumn: {q(tt)}.{q(tc)}", ""]
    write(d / "relationships.tmdl", "\n".join(rel))
    jwrite(SM / "definition.pbism", {"$schema": f"{SCHEMA}/item/semanticModel/definitionProperties/1.0.0/schema.json",
                                     "version": "4.2", "settings": {}})
    jwrite(SM / ".platform", {"$schema": f"{SCHEMA}/gitIntegration/platformProperties/2.0.0/schema.json",
                              "metadata": {"type": "SemanticModel", "displayName": NAME},
                              "config": {"version": "2.0", "logicalId": tag("sm")}})
    return ms


# --------------------------------------------------------------------------------------
# Report helpers
# --------------------------------------------------------------------------------------
def lit(v):
    if isinstance(v, bool):
        s = "true" if v else "false"
    elif isinstance(v, int):
        s = f"{v}L"
    elif isinstance(v, float):
        s = f"{v}D"
    else:
        s = "'" + str(v).replace("'", "''") + "'"
    return {"expr": {"Literal": {"Value": s}}}


def color(hexv):
    return {"solid": {"color": lit(hexv)}}


def C(entity, prop):
    return {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}}


def Mx(prop):
    return {"Measure": {"Expression": {"SourceRef": {"Entity": "Metrics"}}, "Property": prop}}


def proj(field, display=None):
    k = "Column" if "Column" in field else "Measure"
    ent = field[k]["Expression"]["SourceRef"]["Entity"]
    prop = field[k]["Property"]
    p = {"field": field, "queryRef": f"{ent}.{prop}", "nativeQueryRef": prop}
    if display:
        p["displayName"] = display
    return p


def _src(field):
    k = "Column" if "Column" in field else "Measure"
    ent = field[k]["Expression"]["SourceRef"]["Entity"]
    alias = "".join(ch for ch in ent.lower() if ch.isalpha())[:1] or "t"
    return ent, alias, {k: {"Expression": {"SourceRef": {"Source": alias}}, "Property": field[k]["Property"]}}


def in_cond(field, values):
    ent, alias, src = _src(field)
    vals = [[{"Literal": {"Value": f"{v}L" if isinstance(v, int) else "'" + v.replace("'", "''") + "'"}}] for v in values]
    return ({"Version": 2, "From": [{"Name": alias, "Entity": ent, "Type": 0}],
             "Where": [{"Condition": {"In": {"Expressions": [src], "Values": vals}}}]})


_fid = [0]


def in_filter(field, values):
    _fid[0] += 1
    return {"name": f"f{_fid[0]}", "field": field, "type": "Categorical", "filter": in_cond(field, values)}


def cmp_filter(field, kind, value):
    # ComparisonKind: 0 =, 1 >, 2 >=, 3 <, 4 <=
    _fid[0] += 1
    ent, alias, src = _src(field)
    return {"name": f"f{_fid[0]}", "field": field, "type": "Advanced",
            "filter": {"Version": 2, "From": [{"Name": alias, "Entity": ent, "Type": 0}],
                       "Where": [{"Condition": {"Comparison": {"ComparisonKind": kind, "Left": src,
                                                                "Right": {"Literal": {"Value": f"{value}L"}}}}}]}}


def series_colors(field, mapping):
    out = []
    for val, hexv in mapping.items():
        out.append({"selector": {"data": [{"scopeId": {"Comparison": {
            "ComparisonKind": 0, "Left": field, "Right": {"Literal": {"Value": "'" + val + "'"}}}}}]},
            "properties": {"fill": color(hexv)}})
    return out


class Page:
    def __init__(self, name, display):
        self.name, self.display = name, display
        self.visuals, self.filters, self.interactions = [], [], []
        self.z = 0

    def add(self, vname, x, y, w, h, visual, title=None, filters=None, alt=None):
        self.z += 1000
        v = {"$schema": VC, "name": vname,
             "position": {"x": x, "y": y, "z": self.z, "height": h, "width": w, "tabOrder": self.z},
             "visual": visual}
        vco = v["visual"].setdefault("visualContainerObjects", {})
        if title is not None:
            vco["title"] = [{"properties": {"show": lit(True), "text": lit(title), "fontSize": lit(11.0),
                                            "fontColor": color(INK), "bold": lit(True)}}]
        if alt or title:
            vco["general"] = [{"properties": {"altText": lit(alt or title)}}]
        if filters:
            v["filterConfig"] = {"filters": filters}
        self.visuals.append(v)

    def no_filter(self, source, targets):
        for t in targets:
            self.interactions.append({"source": source, "target": t, "type": "NoFilter"})


def chart(vtype, roles, sort=None, objects=None):
    vis = {"visualType": vtype, "query": {"queryState": {r: {"projections": p} for r, p in roles.items()}},
           "drillFilterOtherVisuals": True}
    if sort:
        vis["query"]["sortDefinition"] = {"sort": [{"field": f, "direction": d} for f, d in sort], "isDefaultSort": False}
    if objects:
        vis["objects"] = objects
    return vis


def card(measure, label, size=26.0):
    return chart("card", {"Values": [proj(Mx(measure), label)]}, objects={
        "labels": [{"properties": {"fontSize": lit(size), "color": color(INK), "labelDisplayUnits": lit(1.0)}}],
        "categoryLabels": [{"properties": {"show": lit(True), "fontSize": lit(10.0), "color": color(INK2)}}]})


def note_card(measure):
    return chart("card", {"Values": [proj(Mx(measure), " ")]}, objects={
        "labels": [{"properties": {"fontSize": lit(9.0), "color": color(INK2)}}],
        "categoryLabels": [{"properties": {"show": lit(False)}}]})


def textbox(runs):
    paras = []
    for text, size, bold, col in runs:
        paras.append({"textRuns": [{"value": text, "textStyle": {
            "fontSize": f"{size}pt", "fontWeight": "bold" if bold else "normal", "color": col}}]})
    return {"visualType": "textbox", "objects": {"general": [{"properties": {"paragraphs": paras}}]},
            "visualContainerObjects": {"background": [{"properties": {"show": lit(False)}}],
                                       "border": [{"properties": {"show": lit(False)}}]}}


def slicer(field, label, default, group=None):
    s = {"visualType": "slicer",
         "query": {"queryState": {"Values": {"projections": [proj(field, label)]}}},
         "objects": {"data": [{"properties": {"mode": lit("Dropdown")}}],
                     "selection": [{"properties": {"singleSelect": lit(True), "strictSingleSelect": lit(True)}}],
                     "header": [{"properties": {"show": lit(True), "text": lit(label), "fontColor": color(INK2)}}],
                     "general": [{"properties": {"filter": {"filter": in_cond(field, [default])}}}]},
         "drillFilterOtherVisuals": True}
    if group:
        s["syncGroup"] = {"groupName": group, "fieldChanges": True, "filterChanges": True}
    return s


def line(cat, y, series=None, colors=None, ymax=None, labels=False):
    roles = {"Category": [proj(cat[0], cat[1])], "Y": [proj(Mx(y[0]), y[1])]}
    if series:
        roles["Series"] = [proj(series[0], series[1])]
    obj = {"lineStyles": [{"properties": {"showMarker": lit(True), "strokeWidth": lit(3)}}],
           "legend": [{"properties": {"show": lit(True), "position": lit("Top")}}],
           "categoryAxis": [{"properties": {"axisType": lit("Categorical"), "showAxisTitle": lit(False)}}],
           "valueAxis": [{"properties": {"start": lit(0.0), "showAxisTitle": lit(True)}}]}
    if ymax:
        obj["valueAxis"][0]["properties"]["end"] = lit(float(ymax))
    if colors:
        obj["dataPoint"] = colors
    if labels:
        obj["labels"] = [{"properties": {"show": lit(True), "labelDensity": lit(40)}}]
    return chart("lineChart", roles, sort=[(cat[0], "Ascending")], objects=obj)


def bars(cat, y, sort_field=None, highlight=None, base=OTHER_COLOR):
    obj = {"labels": [{"properties": {"show": lit(True), "labelDisplayUnits": lit(1.0)}}],
           "dataPoint": [{"properties": {"fill": color(base)}}]}
    if highlight:
        obj["dataPoint"] += series_colors(cat[0], highlight)
    return chart("clusteredBarChart", {"Category": [proj(cat[0], cat[1])], "Y": [proj(Mx(y[0]), y[1])]},
                 sort=[(sort_field or cat[0], "Ascending")], objects=obj)


def table(cols, sort=None, totals=False, wrap=False, widths=None):
    obj = {"total": [{"properties": {"totals": lit(totals)}}]}
    if widths:
        obj["columnWidth"] = [{"properties": {"value": lit(float(w))}, "selector": {"metadata": proj(f)["queryRef"]}}
                              for (f, _), w in zip(cols, widths)]
    if wrap:
        obj["values"] = [{"properties": {"wordWrap": lit(True)}}]
        obj["columnHeaders"] = [{"properties": {"wordWrap": lit(True)}}]
    return chart("tableEx", {"Values": [proj(f, d) for f, d in cols]}, sort=sort, objects=obj)


def header(p, title, subtitle):
    p.add("header", 24, 4, 1232, 68, textbox([(title, 18, True, TITLE_INK), (subtitle, 9, False, INK2)]))


GEO = C("Geography", "geo")
GEO_COLORS = series_colors(GEO, ATL_COLORS)


def neet_filters(age="Total, 15 to 29 years", gender="Total", geos=(NL, CA)):
    f = [in_filter(C("NEET", "lfs_status"), [NEET_ALL]), in_filter(C("NEET", "education"), [EDU_ALL])]
    if age:
        f.append(in_filter(C("NEET", "age_group"), [age]))
    if gender:
        f.append(in_filter(C("NEET", "gender"), [gender]))
    if geos:
        f.append(in_filter(GEO, list(geos)))
    return f


def lab_filters(char, age="15 to 24 years", gender="Total", geos=(NL, CA)):
    f = [in_filter(C("Labour", "characteristic"), [char])]
    if age:
        f.append(in_filter(C("Labour", "age_group"), [age]))
    if gender:
        f.append(in_filter(C("Labour", "gender"), [gender]))
    if geos:
        f.append(in_filter(GEO, list(geos)))
    return f


def li_filters(group="Persons under 18 years", geos=(NL, CA), line_="Market basket measure, 2023 base"):
    f = [in_filter(C("Low Income", "income_line"), [line_])]
    if group:
        f.append(in_filter(C("Low Income", "person_group"), [group]))
    if geos:
        f.append(in_filter(GEO, list(geos)))
    return f


def iys_filters(geos=(NL,), breakdown="Not applicable"):
    f = [in_filter(C("IYS", "breakdown"), [breakdown])]
    if geos:
        f.append(in_filter(GEO, list(geos)))
    return f


# --------------------------------------------------------------------------------------
# Pages
# --------------------------------------------------------------------------------------
def build_pages(M):
    pages = []
    n, lb, li, iy = M["neet"], M["labour"], M["low_income"], M["iys"]

    # 1. Overview ---------------------------------------------------------------------------
    p = Page("overview", "Overview")
    header(p, "Youth Well-being in Newfoundland and Labrador",
           "Public statistics on youth work, education, low income and support services, NL vs Canada and the Atlantic "
           "provinces. Each figure shows its own latest period. Independent portfolio project; not affiliated with any agency.")
    cards = [
        ("NEET Latest", "NEET rate, 15 to 29 (%)", "NEET Card Note", neet_filters(geos=(NL,))),
        ("Labour Latest", "Unemployment rate, 15 to 24 (%)", "Labour Card Note",
         lab_filters("Unemployment rate", geos=(NL,))),
        ("Low Income Latest", "Children under 18 below poverty line (%)", "Low Income Card Note",
         li_filters(geos=(NL,))),
        ("IYS Latest", "Youth 12-25 using IYS, per 100,000", "IYS Card Note", iys_filters()),
    ]
    for i, (mv, label, mnote, flt) in enumerate(cards):
        x = 24 + i * 311
        p.add(f"kpi{i}", x, 76, 299, 78, card(mv, label), filters=flt, alt=f"{label}, Newfoundland and Labrador")
        p.add(f"kpiNote{i}", x, 152, 299, 34, note_card(mnote), filters=flt)
    p.add("neetTrend", 24, 196, 610, 270,
          line((C("NEET", "year"), "Year (Jan-Mar)"), ("NEET %", "NEET rate (%)"), (GEO, "Geography"), GEO_COLORS, 25),
          title="NEET rate, ages 15 to 29: NL vs Canada (% of age group, Jan-Mar average, StatCan 37-10-0196-01)",
          filters=neet_filters())
    p.add("neetAtlantic", 646, 196, 610, 270,
          bars((GEO, "Geography"), ("NEET Latest", "NEET rate (%)"), C("Geography", "geo_sort"),
               {NL: NL_COLOR, CA: CA_BAR}),
          title=f"NEET rate, ages 15 to 29, {n['period_label']}: Atlantic provinces and Canada (%)",
          filters=neet_filters(geos=ATL5))
    runs = [("Key findings (details, sources and caveats on the Data & Methods page)", 11, True, TITLE_INK)]
    for f in M["findings"]:
        runs.append((f"{f['id']}. {f['title']}.", 9.5, False, INK))
    runs.append(("Population patterns only: these figures do not measure the impact of any program.", 9, False, INK2))
    p.add("findings", 24, 478, 1232, 230, textbox(runs))
    pages.append(p)

    # 2. Employment & education ---------------------------------------------------------------
    p = Page("employment", "Employment & Education")
    header(p, "Employment & Education",
           "NEET = share of ALL youth not working and not in school or training (includes people not looking for work). "
           "Unemployment rate = share of the LABOUR FORCE looking for work. Different denominators, separate charts.")
    p.add("slNeetAge", 24, 74, 200, 56, slicer(C("NEET", "age_group"), "NEET age group", "Total, 15 to 29 years"))
    p.add("slNeetGender", 232, 74, 160, 56, slicer(C("NEET", "gender"), "NEET gender", "Total"))
    p.add("slLabAge", 646, 74, 200, 56, slicer(C("Labour", "age_group"), "Labour force age group", "15 to 24 years"))
    p.add("slLabGender", 854, 74, 160, 56, slicer(C("Labour", "gender"), "Labour force gender", "Total"))
    p.add("neetSel", 24, 138, 610, 280,
          line((C("NEET", "year"), "Year (Jan-Mar)"), ("NEET %", "NEET rate (%)"), (GEO, "Geography"), GEO_COLORS, 30),
          title="NEET rate for the selected age group and gender: NL vs Canada (%, Jan-Mar average)",
          filters=neet_filters(age=None, gender=None))
    p.add("urSel", 646, 138, 610, 280,
          line((C("Labour", "year"), "Year"), ("Labour Rate", "Unemployment rate (%)"), (GEO, "Geography"), GEO_COLORS, 30),
          title="Unemployment rate for the selected age group and gender: Atlantic provinces and Canada (%, annual)",
          filters=lab_filters("Unemployment rate", age=None, gender=None, geos=ATL5) + [cmp_filter(C("Labour", "year"), 2, 2015)])
    p.add("neetGender", 24, 428, 400, 280,
          line((C("NEET", "year"), "Year (Jan-Mar)"), ("NEET %", "NEET rate (%)"), (C("NEET", "gender"), "Gender"),
               series_colors(C("NEET", "gender"), {"Men+": NL_COLOR, "Women+": "#eb6834"}), 30),
          title="NL NEET rate by gender, ages 15 to 29 (%)",
          filters=neet_filters(gender=None, geos=(NL,)) + [in_filter(C("NEET", "gender"), ["Men+", "Women+"])])
    p.add("neetGap", 436, 428, 400, 280,
          table([(C("NEET", "year"), "Year"), (Mx("NEET %"), "NL %"), (Mx("NEET Canada"), "Canada %"),
                 (Mx("NEET Gap vs Canada (pts)"), "Gap (pts)"), (Mx("NEET 95% Margin"), "NL +/- (95%)"),
                 (Mx("NEET Gap Significant"), "Gap outside sampling error?")], sort=[(C("NEET", "year"), "Descending")]),
          title="NEET gap, NL minus Canada, for the selected age group and gender",
          filters=neet_filters(age=None, gender=None, geos=(NL,)))
    p.add("erSel", 848, 428, 408, 280,
          line((C("Labour", "year"), "Year"), ("Labour Rate", "Employment rate (%)"), (GEO, "Geography"), GEO_COLORS, 80),
          title="Employment rate, selected age group and gender: NL vs Canada (% of population)",
          filters=lab_filters("Employment rate", age=None, gender=None) + [cmp_filter(C("Labour", "year"), 2, 2015)])
    p.no_filter("slNeetAge", ["neetGender"])
    p.no_filter("slNeetGender", ["neetGender"])
    pages.append(p)

    # 3. Housing & economic vulnerability --------------------------------------------------------
    p = Page("housing", "Housing & Economic Vulnerability")
    header(p, "Housing & Economic Vulnerability",
           "Poverty = below Canada's Official Poverty Line (Market Basket Measure, 2023 base, 2020 onward). No youth age band "
           "is published. Housing figures are national context from other sources and are never combined with poverty rates.")
    p.add("slGroup", 24, 74, 300, 56, slicer(C("Low Income", "person_group"), "Population group", "Persons under 18 years"))
    p.add("povSel", 24, 138, 610, 270,
          line((C("Low Income", "year"), "Year"), ("Low Income %", "% below poverty line"), (GEO, "Geography"), GEO_COLORS, 40),
          title="Share below the poverty line (MBM 2023 base) for the selected group: NL vs Canada (%)",
          filters=li_filters(group=None))
    p.add("povAtl", 646, 138, 610, 270,
          table([(GEO, "Geography"), (Mx("Low Income Latest Period"), "Year"), (Mx("Low Income Latest"), "% below line"),
                 (Mx("Low Income Latest Flag"), "Quality flag"), (Mx("Low Income Latest Gap (pts)"), "Gap vs Canada (pts)")],
                sort=[(C("Geography", "geo_sort"), "Ascending")]),
          title="Latest year, selected group: Atlantic provinces and Canada (quality A excellent ... E use with caution)",
          filters=li_filters(group=None, geos=ATL5))
    p.add("shelter", 24, 420, 610, 288,
          line((C("Housing Context", "period"), "Year"), ("Context Value", "Shelter users per 10,000"),
               (C("Housing Context", "age_group"), "Age group"), None, 70),
          title="CANADA ONLY: emergency shelter users per 10,000 people, by youth age group (National Shelter Study 2025)",
          filters=[in_filter(C("Housing Context", "measure_id"), ["shelter_rate"])])
    h = M["housing"]
    p.add("housingNote", 646, 420, 610, 288, textbox([
        ("Housing context and what is missing", 11, True, TITLE_INK),
        (f"Canada, 2025: about {h['shelter_users_2025']:,} people used an emergency shelter. Youth 13 to 24 were "
         f"{h['youth_share_2025']}% of shelter users (down from {h['youth_share_2015']}% in 2015); average stays in youth "
         f"shelters rose from {h['youth_stay_2015']} to {h['youth_stay_2025']} days.", 9.5, False, INK),
        (f"2020-2022 Point-in-Time Counts: {h['pit_first_before_25']}% of respondents first experienced homelessness before "
         f"age 25; {h['pit_youth_interpersonal']}% of youth cited interpersonal issues for their latest housing loss "
         f"(vs {h['pit_older_interpersonal']}% of people 25+).", 9.5, False, INK),
        ("No NL youth homelessness estimate is published in these sources, and none is inferred here. Shelter data cover "
         "about half of shelters and exclude domestic-violence shelters, transitional housing and hidden homelessness "
         "(couch surfing), which is common among youth.", 9.5, False, INK2),
        ("Sources: Housing, Infrastructure and Communities Canada, National Shelter Study 2025 Update; Youth homelessness "
         "data snapshot.", 8.5, False, INK2)]))
    pages.append(p)

    # 4. Access to support services ------------------------------------------------------------
    p = Page("services", "Access to Support Services")
    header(p, "Access to Support Services",
           "Youth aged 12 to 25 who accessed mental health, substance use and well-being support through Integrated Youth "
           "Services (IYS; in NL, Becket), per 100,000 youth. Use of services is not need, quality or outcome.")
    p.add("iysTrend", 24, 76, 610, 300,
          line((C("IYS", "fiscal_year"), "Fiscal year"), ("IYS Rate per 100k", "Per 100,000 youth"), (GEO, "Geography"),
               GEO_COLORS, 1200),
          title="IYS access rate: NL vs Canada (per 100,000 youth 12-25; Canada = reporting provinces only)",
          filters=iys_filters(geos=(NL, CA)))
    p.add("iysProv", 646, 76, 610, 300,
          bars((GEO, "Province"), ("IYS Latest", "Per 100,000 youth"), Mx("IYS Latest"), {NL: NL_COLOR, CA: CA_BAR}),
          title=f"IYS access rate by reporting province, {iy['latest_fy']} (per 100,000 youth 12-25)",
          filters=iys_filters(geos=None) + [cmp_filter(C("IYS", "fiscal_year_start"), 0, int(iy["latest_fy"][:4]))])
    p.add("iysAge", 24, 388, 400, 320,
          bars((C("IYS", "breakdown_value"), "Age group"), ("IYS Rate per 100k", "Per 100,000"), C("IYS", "breakdown_value"),
               base=NL_COLOR),
          title=f"NL by age group, {iy['latest_fy']} (per 100,000 youth in each group)",
          filters=iys_filters(breakdown="Age group") + [cmp_filter(C("IYS", "fiscal_year_start"), 0, int(iy["latest_fy"][:4])),
                                                         in_filter(C("IYS", "breakdown_value"), ["12 to 14", "15 to 17", "18 to 21", "22 to 25"])])
    p.add("iysTable", 436, 388, 480, 320,
          table([(C("IYS", "fiscal_year"), "Fiscal year"), (Mx("IYS Rate per 100k"), "Rate per 100,000"),
                 (Mx("IYS Youth Served"), "Youth served"), (Mx("IYS Visits"), "Visits"), (Mx("IYS Sites"), "Sites"),
                 (Mx("IYS Coverage"), "Data coverage")], sort=[(C("IYS", "fiscal_year"), "Ascending")]),
          title="NL figures as published by CIHI", filters=iys_filters())
    p.add("iysNote", 928, 388, 328, 320, textbox([
        ("Reading these numbers", 11, True, TITLE_INK),
        ("NL coverage was partial in 2022-2023 and 2023-2024. CIHI notes reporting practices changed in some jurisdictions "
         "in 2024-2025 and 2025-2026, so year-to-year changes need caution.", 9.5, False, INK),
        (f"The Canada rate covers only provinces with reporting IYS networks ({', '.join(iy['reporting_jurisdictions'])} "
         f"in {iy['latest_fy']}). PEI had no operational IYS site in the data.", 9.5, False, INK),
        ("Source: CIHI, Youth age 12 to 25 who accessed IYS (indicator data file, Oct 2026).", 8.5, False, INK2)]))
    pages.append(p)

    # 5. Data & methods ---------------------------------------------------------------------------
    p = Page("methods", "Data & Methods")
    header(p, "Data & Methods",
           "Every figure traces to a published table. Suppressed (x), unreliable (F) and unavailable (..) values stay blank, "
           "never zero. Gaps are percentage points (pts). NEET gaps are tested with published standard errors (95%).")
    p.add("findingsTable", 24, 76, 1232, 360,
          table([(C("Findings", "id"), "#"), (C("Findings", "title"), "Finding"), (C("Findings", "text"), "Evidence"),
                 (C("Findings", "caveat"), "Caveat"), (C("Findings", "follow_up"), "Follow-up question")],
                sort=[(C("Findings", "id"), "Ascending")], wrap=True, widths=[34, 220, 430, 300, 220]),
          title="Findings with evidence, caveats and follow-up research questions")
    p.add("sourcesTable", 24, 448, 1232, 260,
          table([(C("Sources", "source_id"), "ID"), (C("Sources", "provider"), "Provider"), (C("Sources", "table_id"), "Table"),
                 (C("Sources", "retrieved_utc"), "Retrieved (UTC)"), (C("Sources", "status"), "Status"),
                 (C("Sources", "landing_url"), "Link")], sort=[(C("Sources", "source_id"), "Ascending")], wrap=True,
                widths=[34, 250, 190, 130, 150, 440]),
          title="Sources (full manifest with checksums and licences: data/metadata/source_manifest.csv)")
    pages.append(p)
    return pages


def theme():
    return {"name": "YouthWellbeingNL",
            "dataColors": [NL_COLOR, "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"],
            "foreground": INK, "foregroundNeutralSecondary": INK2, "background": "#FFFFFF",
            "tableAccent": NL_COLOR, "good": "#008300", "neutral": "#eda100", "bad": "#e34948",
            "textClasses": {"label": {"fontFace": "Segoe UI", "fontSize": 9, "color": INK2},
                            "title": {"fontFace": "Segoe UI Semibold", "fontSize": 11, "color": INK},
                            "callout": {"fontFace": "Segoe UI Semibold", "fontSize": 26, "color": INK}},
            "visualStyles": {
                "*": {"*": {"background": [{"show": True, "color": {"solid": {"color": "#FFFFFF"}}, "transparency": 0}],
                            "border": [{"show": True, "color": {"solid": {"color": "#E6E4DF"}}, "radius": 6}],
                            "dropShadow": [{"show": False}], "visualHeader": [{"show": True}]}},
                "page": {"*": {"background": [{"color": {"solid": {"color": "#F5F4F0"}}, "transparency": 0}]}}}}


def build_report(metrics):
    d = RP / "definition"
    if RP.exists():
        shutil.rmtree(RP)
    pages = build_pages(metrics)
    ver = {"visual": "2.6.0", "report": "3.0.0", "page": "2.1.0"}
    jwrite(d / "version.json", {"$schema": f"{SCHEMA}/item/report/definition/versionMetadata/1.0.0/schema.json",
                                "version": "2.0.0"})
    jwrite(d / "report.json", {
        "$schema": f"{SCHEMA}/item/report/definition/report/3.0.0/schema.json",
        "themeCollection": {
            "baseTheme": {"name": BASE_THEME, "reportVersionAtImport": ver, "type": "SharedResources"},
            "customTheme": {"name": f"{NAME}.json", "reportVersionAtImport": ver, "type": "RegisteredResources"}},
        "resourcePackages": [
            {"name": "SharedResources", "type": "SharedResources",
             "items": [{"name": BASE_THEME, "path": f"BaseThemes/{BASE_THEME}.json", "type": "BaseTheme"}]},
            {"name": "RegisteredResources", "type": "RegisteredResources",
             "items": [{"name": f"{NAME}.json", "path": f"{NAME}.json", "type": "CustomTheme"}]}],
        "settings": {"useStylableVisualContainerHeader": True, "defaultDrillFilterOtherVisuals": True,
                     "allowChangeFilterTypes": True, "useEnhancedTooltips": True},
    })
    jwrite(d / "pages" / "pages.json", {
        "$schema": f"{SCHEMA}/item/report/definition/pagesMetadata/1.1.0/schema.json",
        "pageOrder": [p.name for p in pages], "activePageName": pages[0].name})
    for p in pages:
        pj = {"$schema": PAGE, "name": p.name, "displayName": p.display, "displayOption": "FitToPage",
              "height": 720, "width": 1280}
        if p.filters:
            pj["filterConfig"] = {"filters": p.filters}
        if p.interactions:
            pj["visualInteractions"] = p.interactions
        jwrite(d / "pages" / p.name / "page.json", pj)
        for v in p.visuals:
            jwrite(d / "pages" / p.name / "visuals" / v["name"] / "visual.json", v)
    sr = RP / "StaticResources"
    jwrite(sr / "RegisteredResources" / f"{NAME}.json", theme())
    if BASE_THEME_SRC.exists():
        (sr / "SharedResources" / "BaseThemes").mkdir(parents=True, exist_ok=True)
        shutil.copy(BASE_THEME_SRC, sr / "SharedResources" / "BaseThemes" / f"{BASE_THEME}.json")
    jwrite(RP / "definition.pbir", {"$schema": f"{SCHEMA}/item/report/definitionProperties/2.0.0/schema.json",
                                    "version": "4.0", "datasetReference": {"byPath": {"path": f"../{NAME}.SemanticModel"}}})
    jwrite(RP / ".platform", {"$schema": f"{SCHEMA}/gitIntegration/platformProperties/2.0.0/schema.json",
                              "metadata": {"type": "Report", "displayName": NAME},
                              "config": {"version": "2.0", "logicalId": tag("rp")}})
    jwrite(POWERBI_DIR / f"{NAME}.pbip", {"$schema": f"{SCHEMA}/pbip/pbipProperties/1.0.0/schema.json",
                                          "version": "1.0", "artifacts": [{"report": {"path": f"{NAME}.Report"}}],
                                          "settings": {"enableAutoRecovery": True}})
    write(POWERBI_DIR / ".gitignore", "**/.pbi/localSettings.json\n**/.pbi/cache.abf\n")
    return pages


def main():
    metrics = json.loads(METRICS_JSON.read_text(encoding="utf-8"))
    support_tables(metrics)
    ms = build_model()
    pages = build_report(metrics)
    n = sum(len(p.visuals) for p in pages)
    print(f"  {NAME}.pbip: {len(pages)} pages / {n} visuals / {len(ms)} measures; DataFolder = {PROCESSED_DIR.resolve()}")


if __name__ == "__main__":
    main()
