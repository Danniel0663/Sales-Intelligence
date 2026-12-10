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
    if heading:
        title, description = heading
        visual["objects"] = {"general": [{"properties": {"paragraphs": [
            {"textRuns": [{"value": title, "textStyle": {"fontSize": "26pt", "fontWeight": "bold", "color": "#123047"}}]},
            {"textRuns": [{"value": description, "textStyle": {"fontSize": "11pt", "color": "#3C5668"}}]},
        ]}}]}
    elif kind != "card":
        escaped_label = label.replace("'", "''")
        visual["visualContainerObjects"] = {"title": [{"properties": {
            "show": expression("true"), "text": expression(f"'{escaped_label}'"),
        }}]}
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
            "name": name, "displayName": label, "displayOption": "FitToPage", "height": 720, "width": 1280,
        }))

    sales, customers, forecast = [root / page_id for page_id in ids]
    add_visual(sales, "Encabezado", "textbox", (28, 14, 1224, 86), heading=(
        "Sales Intelligence | Ventas",
        "Online Retail · 2010–2011 · GBP · Selecciona un país para explorar sus indicadores.",
    ))
    for position, measure in enumerate(MEASURES["Ventas"]):
        add_visual(sales, measure, "card", (28 + position * 306, 104, 286, 116),
                   {"Values": [("Ventas", measure, "Measure")]})
    net = ("Ventas", "Ventas netas", "Measure")
    month = ("Ventas", "Mes", "Column")
    add_visual(sales, "Ventas netas por mes", "lineChart", (28, 239, 755, 440),
               {"Category": [month], "Y": [net]}, sort=(month, "Ascending"))
    add_visual(sales, "Ventas netas por país", "barChart", (802, 239, 431, 440),
               {"Category": [("Ventas", "País", "Column")], "Y": [net]}, sort=(net, "Descending"))

    add_visual(customers, "Encabezado", "textbox", (28, 14, 1224, 86), heading=(
        "Segmentación de clientes",
        "RFM · Clientes identificados con al menos una compra válida · Corte al día siguiente del último registro.",
    ))
    segment = ("Clientes", "Segmento", "Column")
    identified = ("Clientes", "Clientes segmentados", "Measure")
    add_visual(customers, "Clientes segmentados", "card", (28, 104, 280, 112), {"Values": [identified]})
    add_visual(customers, "Ventas de clientes", "card", (328, 104, 280, 112),
               {"Values": [("Clientes", "Ventas de clientes", "Measure")]})
    add_visual(customers, "Clientes por segmento", "barChart", (28, 233, 570, 410),
               {"Category": [segment], "Y": [identified]}, sort=(identified, "Descending"))
    add_visual(customers, "Características de cada segmento", "tableEx", (615, 233, 610, 410),
               {"Values": [("Clientes", column, "Column") for column in SEGMENT_COLUMNS]})

    add_visual(forecast, "Encabezado", "textbox", (28, 14, 1224, 86), heading=(
        "Pronóstico de ventas netas",
        "Horizonte de siete días · Ejercicio histórico · El error se mide en una ventana de prueba de 28 días.",
    ))
    forecast_day = ("Pronóstico", "Día", "Column")
    add_visual(forecast, "Predicción diaria en GBP", "lineChart", (28, 112, 730, 530),
               {"Category": [forecast_day], "Y": [("Pronóstico", "Venta prevista", "Measure")]},
               sort=(forecast_day, "Ascending"))
    add_visual(forecast, "Error en la prueba temporal", "tableEx", (780, 112, 459, 245),
               {"Values": [("Evaluación", column, "Column") for column in TEST_COLUMNS]})
    add_visual(forecast, "Valores pronosticados", "tableEx", (780, 372, 459, 270),
               {"Values": [("Pronóstico", column, "Column") for column in FORECAST_COLUMNS]})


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
