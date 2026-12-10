"""Regenerate the Power BI project using aggregated PostgreSQL data."""
from base64 import b64encode
import json
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5
import zlib

from sqlalchemy import text

from src.database import create_database_engine
from src.explore import write_output

ROOT = Path(__file__).resolve().parent
NAME = "Sales Intelligence"
REPORT_NAME = f"{NAME}.Report"
MODEL_NAME = f"{NAME}.SemanticModel"
SCHEMA = "https://developer.microsoft.com/json-schemas/fabric"
CURRENCY = '"£"#,0.00;-"£"#,0.00'
WHOLE = "#,0"
SALES_COLUMNS = {
    "Mes": "string", "País": "string", "Ventas brutas GBP": "decimal",
    "Devoluciones GBP": "decimal", "Ventas netas GBP": "decimal", "Líneas de venta": "int64",
}
SEGMENT_COLUMNS = {
    "Segmento": "string", "Clientes": "int64", "Recencia media (días)": "double",
    "Facturas medias": "double", "Ventas netas GBP": "decimal",
}
FORECAST_COLUMNS = {"Día": "string", "Ventas netas previstas GBP": "decimal"}
TEST_COLUMNS = {"Modelo": "string", "MAE GBP": "decimal", "RMSE GBP": "decimal", "WAPE (%)": "double"}
MEASURES = {
    "Ventas": {
        "Ventas brutas": ("Ventas brutas GBP", CURRENCY),
        "Devoluciones": ("Devoluciones GBP", CURRENCY),
        "Ventas netas": ("Ventas netas GBP", CURRENCY),
        "Líneas vendidas": ("Líneas de venta", WHOLE),
    },
    "Clientes": {
        "Clientes segmentados": ("Clientes", WHOLE),
        "Ventas de clientes": ("Ventas netas GBP", CURRENCY),
    },
    "Pronóstico": {"Venta prevista": ("Ventas netas previstas GBP", CURRENCY)},
}


def save_json(path: Path, document: dict):
    write_output(path, json.dumps(document, indent=2, ensure_ascii=False, allow_nan=False) + "\n")


def envelope(schema: str, data: dict) -> dict:
    return {"$schema": f"{SCHEMA}/{schema}/schema.json", **data}


def item_metadata(folder: Path, kind: str):
    save_json(folder / ".platform", envelope("gitIntegration/platformProperties/2.0.0", {
        "metadata": {"type": kind, "displayName": NAME},
        "config": {"version": "2.0", "logicalId": str(uuid5(NAMESPACE_URL, f"sales-intelligence/{kind}"))},
    }))


def model_table(name: str, columns: dict, rows: list) -> dict:
    # Power Query expects the Deflate stream without a zlib wrapper.
    compressor = zlib.compressobj(level=9, wbits=-15)
    encoded = json.dumps(rows, ensure_ascii=False, separators=(",", ":"), default=str).encode("utf-8")
    packed = b64encode(compressor.compress(encoded) + compressor.flush()).decode("ascii")
    names = ", ".join(json.dumps(column, ensure_ascii=False) for column in columns)
    m_types = {"string": "type text", "int64": "Int64.Type", "decimal": "Currency.Type", "double": "type number"}
    transforms = ", ".join(
        f'{{"{column}", {m_types[kind]}}}' for column, kind in columns.items()
    )
    table = {
        "name": name,
        "columns": [
            {"name": column, "dataType": kind, "sourceColumn": column, "summarizeBy": "none"}
            for column, kind in columns.items()
        ],
        "partitions": [{
            "name": name, "mode": "import",
            "source": {"type": "m", "expression": [
                "let",
                f'    Snapshot = Json.Document(Binary.Decompress(Binary.FromText("{packed}", BinaryEncoding.Base64), Compression.Deflate)),',
                f"    Source = Table.FromRows(Snapshot, {{{names}}}),",
                f'    Typed = Table.TransformColumnTypes(Source, {{{transforms}}}, "en-GB")',
                "in",
                "    Typed",
            ]},
        }],
    }
    for column in table["columns"]:
        if column["name"].endswith(" GBP"):
            column["formatString"] = CURRENCY
    measures = MEASURES.get(name, {})
    if measures:
        table["measures"] = [
            {"name": label, "expression": f"SUM('{name}'[{column}])", "formatString": formatting}
            for label, (column, formatting) in measures.items()
        ]
    return table


def source_ref(entity, property_name, kind):
    return {kind: {"Expression": {"SourceRef": {"Entity": entity}}, "Property": property_name}}


def expression(value: str) -> dict:
    return {"expr": {"Literal": {"Value": value}}}


INK = "#102340"
PAPER = "#E8EDF4"
ACCENT = "#2A528B"
HIGHLIGHT = "#BDE8D8"
BRAND_MARK = "retail-pulse2026121001.png"
HEADER_TEXT = "#D4E0EF"


def color(value):
    return {"solid": {"color": expression(f"'{value}'")}}


def properties(**values):
    return [{"properties": values}]


def format_visual(visual, label, kind, heading):
    if heading:
        title, description = heading
        visual["objects"] = {"general": properties(paragraphs=[
            {"textRuns": [{"value": title, "textStyle": {
                "fontSize": "30pt", "fontWeight": "bold", "color": "#FFFFFF",
            }}]},
            {"textRuns": [{"value": description, "textStyle": {
                "fontSize": "11pt", "color": HEADER_TEXT,
            }}]},
        ])}
        visual["visualContainerObjects"] = {
            "background": properties(show=expression("true"), color=color(INK), transparency=expression("0D")),
        }
        return

    label = label.replace("'", "''")
    visual["visualContainerObjects"] = {
        "background": properties(show=expression("true"), color=color("#FFFFFF"), transparency=expression("0D")),
        "title": properties(show=expression("true"), text=expression(f"'{label}'"),
                            fontColor=color(INK), fontSize=expression("12D")),
    }
    if kind == "card":
        primary = label in {"Ventas netas", "Valor contratado (COP)"}
        if primary:
            visual["visualContainerObjects"]["background"][0]["properties"]["color"] = color(HIGHLIGHT)
        visual["objects"] = {
            "labels": properties(color=color(INK), fontSize=expression("28D")),
            "categoryLabels": properties(show=expression("false")),
        }
    elif kind in {"barChart", "columnChart"}:
        visual["objects"] = {"dataPoint": properties(defaultColor=color(ACCENT))}
    elif kind == "lineChart":
        visual["objects"] = {"dataPoint": properties(defaultColor=color(ACCENT))}


def add_visual(page_path, label, kind, bounds, roles=None, *, sort=None, heading=None):
    short_id = uuid5(NAMESPACE_URL, f"{page_path.name}/{label}").hex[:20]
    x, y, width, height = bounds
    visual = {"visualType": kind}
    document = {
        "name": short_id,
        "position": {"x": x, "y": y, "z": y * 10 + x, "width": width, "height": height, "tabOrder": y * 10 + x},
        "visual": visual,
    }
    if roles:
        visual["query"] = {"queryState": {
            role: {"projections": [
                {"field": source_ref(*field), "queryRef": f"{field[0]}.{field[1]}", "nativeQueryRef": field[1],
                 "active": True}
                for field in fields
            ]} for role, fields in roles.items()
        }}
    if sort:
        field, direction = sort
        visual["query"]["sortDefinition"] = {"sort": [{"field": source_ref(*field), "direction": direction}]}
    if kind == "image":
        visual["objects"] = {"general": properties(imageUrl={"expr": {"ResourcePackageItem": {
            "PackageName": "RegisteredResources", "PackageType": 1, "ItemName": BRAND_MARK,
        }}})}
    else:
        format_visual(visual, label, kind, heading)
    save_json(page_path / "visuals" / short_id / "visual.json",
              envelope("item/report/definition/visualContainer/2.0.0", document))


def build_report():
    folder = ROOT / REPORT_NAME
    definition = folder / "definition"
    item_metadata(folder, "Report")
    save_json(ROOT / f"{NAME}.pbip", envelope("pbip/pbipProperties/1.0.0", {
        "version": "1.0", "artifacts": [{"report": {"path": REPORT_NAME}}],
        "settings": {"enableAutoRecovery": True},
    }))
    save_json(folder / "definition.pbir", envelope("item/report/definitionProperties/2.0.0", {
        "version": "4.0", "datasetReference": {"byPath": {"path": f"../{MODEL_NAME}"}},
    }))
    save_json(definition / "version.json", envelope("item/report/definition/versionMetadata/1.0.0", {"version": "2.0.0"}))
    save_json(definition / "report.json", envelope("item/report/definition/report/3.1.0", {
        "themeCollection": {"baseTheme": {
            "name": "CY25SU12", "type": "SharedResources",
            "reportVersionAtImport": {"visual": "2.5.0", "report": "3.1.0", "page": "2.3.0"},
        }},
        "resourcePackages": [{
            "name": "RegisteredResources", "type": "RegisteredResources",
            "items": [{"name": BRAND_MARK, "path": BRAND_MARK, "type": "Image"}],
        }],
        "settings": {"defaultFilterActionIsDataFilter": True},

    }))

    labels = ["Ventas", "Clientes RFM", "Pronóstico"]
    ids = [uuid5(NAMESPACE_URL, f"sales-intelligence/{label}").hex[:20] for label in labels]
    root = definition / "pages"
    save_json(root / "pages.json", envelope("item/report/definition/pagesMetadata/1.0.0", {
        "pageOrder": ids, "activePageName": ids[0],
    }))
    for name, label in zip(ids, labels, strict=True):
        save_json(root / name / "page.json", envelope("item/report/definition/page/2.0.0", {
            "name": name, "displayName": label, "displayOption": "FitToPage", "height": 760, "width": 1280,
            "objects": {"background": properties(color=color(PAPER), transparency=expression("0D"))},
        }))

    sales, customers, forecast = [root / page_id for page_id in ids]
    add_visual(sales, "Encabezado", "textbox", (28, 24, 1224, 100), heading=(
        "Pulso de ventas",
        "Sales Intelligence  /  Online Retail 2010–2011  /  Libras esterlinas. Selecciona un país para explorar su serie.",
    ))
    for position, measure in enumerate(("Ventas netas", "Ventas brutas", "Devoluciones", "Líneas vendidas")):
        add_visual(sales, measure, "card", (28 + position * 310, 144, 294, 115),
                   {"Values": [("Ventas", measure, "Measure")]})
    net = ("Ventas", "Ventas netas", "Measure")
    month = ("Ventas", "Mes", "Column")
    add_visual(sales, "Ventas netas por mes", "lineChart", (28, 279, 744, 453),
               {"Category": [month], "Y": [net]}, sort=(month, "Ascending"))
    add_visual(sales, "Ventas netas por país", "barChart", (792, 279, 460, 453),
               {"Category": [("Ventas", "País", "Column")], "Y": [net]}, sort=(net, "Descending"))

    add_visual(customers, "Encabezado", "textbox", (28, 24, 1224, 100), heading=(
        "Segmentación de clientes",
        "RFM · Clientes identificados con al menos una compra válida · Corte al día siguiente del último registro.",
    ))
    segment = ("Clientes", "Segmento", "Column")
    identified = ("Clientes", "Clientes segmentados", "Measure")
    add_visual(customers, "Clientes segmentados", "card", (28, 144, 294, 105), {"Values": [identified]})
    add_visual(customers, "Ventas de clientes", "card", (338, 144, 294, 105),
               {"Values": [("Clientes", "Ventas de clientes", "Measure")]})
    add_visual(customers, "Clientes por segmento", "barChart", (28, 269, 550, 463),
               {"Category": [segment], "Y": [identified]}, sort=(identified, "Descending"))
    add_visual(customers, "Características de cada segmento", "tableEx", (598, 269, 654, 463),
               {"Values": [("Clientes", column, "Column") for column in SEGMENT_COLUMNS]})

    add_visual(forecast, "Encabezado", "textbox", (28, 24, 1224, 100), heading=(
        "Pronóstico de ventas netas",
        "Horizonte de siete días · Ejercicio histórico · El error se mide en una ventana de prueba de 28 días.",
    ))
    forecast_day = ("Pronóstico", "Día", "Column")
    add_visual(forecast, "Predicción diaria en GBP", "lineChart", (28, 144, 744, 588),
               {"Category": [forecast_day], "Y": [("Pronóstico", "Venta prevista", "Measure")]},
               sort=(forecast_day, "Ascending"))
    add_visual(forecast, "Error en la prueba temporal", "tableEx", (792, 144, 460, 253),
               {"Values": [("Evaluación", column, "Column") for column in TEST_COLUMNS]})
    add_visual(forecast, "Valores pronosticados", "tableEx", (792, 417, 460, 315),
               {"Values": [("Pronóstico", column, "Column") for column in FORECAST_COLUMNS]})

    for page_id in ids:
        add_visual(root / page_id, "Marca del informe", "image", (1168, 42, 62, 62))


def load_tables(connection):
    sales = connection.execute(text("""
        SELECT to_char(sale_date, 'YYYY-MM'), country, sum(gross_sales_gbp), sum(returns_gbp),
               sum(net_sales_gbp), sum(sale_lines)::bigint
        FROM analytics.daily_country GROUP BY 1, 2 ORDER BY 1, 2
    """)).all()
    segments = connection.execute(text("""
        SELECT segment, customers, avg_recency_days, avg_orders, net_sales_gbp
        FROM analytics.segment_summary ORDER BY customers DESC, segment
    """)).all()
    daily_forecast = connection.execute(text("""
        SELECT forecast_date, net_sales_gbp FROM analytics.forecast_daily ORDER BY forecast_date
    """)).all()
    run = connection.execute(text("""
        SELECT run.model_name, run.test_metrics
        FROM analytics.forecast_run AS run JOIN warehouse.dataset_load AS load USING (source_sha256)
    """)).mappings().one()
    metrics = run["test_metrics"]
    comparisons = [
        [label, scores["mae_gbp"], scores["rmse_gbp"], scores["wape_pct"]]
        for label, scores in ((run["model_name"], metrics["selected"]),
                              ("Referencia semanal", metrics["baseline"]))
    ]
    return [
        model_table("Ventas", SALES_COLUMNS, [list(row) for row in sales]),
        model_table("Clientes", SEGMENT_COLUMNS, [list(row) for row in segments]),
        model_table("Pronóstico", FORECAST_COLUMNS, [list(row) for row in daily_forecast]),
        model_table("Evaluación", TEST_COLUMNS, comparisons),
    ]


def main():
    engine = create_database_engine()
    try:
        with engine.connect().execution_options(isolation_level="REPEATABLE READ") as connection:
            tables = load_tables(connection)
    finally:
        engine.dispose()
    model = ROOT / MODEL_NAME
    item_metadata(model, "SemanticModel")
    save_json(model / "definition.pbism", envelope("item/semanticModel/definitionProperties/1.0.0", {
        "version": "1.0", "settings": {},
    }))
    save_json(model / "model.bim", {
        "name": NAME, "compatibilityLevel": 1601,
        "model": {
            "culture": "es-CO", "sourceQueryCulture": "en-GB", "defaultPowerBIDataSourceVersion": "powerBI_V3",
            "tables": tables,
        },
    })
    build_report()
    print(f"Power BI project: {ROOT / f'{NAME}.pbip'}")


if __name__ == "__main__":
    main()
