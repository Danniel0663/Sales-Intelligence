# Exploración inicial / Initial data profile

**Archivo / Workbook** · online_retail.xlsx · 23,715,344 bytes · SHA-256: `43465a06f2ccf7c8b5bd2892bc7defb52f97487934fe93b16ae4c3936424676d`

**Dimensiones / Dimensions** · 541,909 filas / rows × 8 columnas / columns. Memoria estimada / Estimated memory: 177,513,667 bytes.

**Periodo observado / Observed date range** · 2010-12-01T08:26:00 — 2011-12-09T12:50:00 (hora del archivo / workbook time).

## Indicadores / Metrics

| Indicador / Metric | Valor / Value |
| --- | --- |
| Filas duplicadas adicionales / Additional duplicate rows | 5,268 |
| Clientes identificados / Identified customers | 4,372 |
| Códigos de producto / Distinct stock codes | 4,070 |
| Valores de país / Distinct country labels | 38 |
| Facturas distintas / Distinct invoices | 25,900 |
| Líneas con prefijo C / Rows with C-prefixed invoice | 9,288 |
| Facturas distintas con prefijo C / Distinct C-prefixed invoices | 3,836 |
| Líneas con cantidad negativa / Negative quantity rows | 10,624 |
| Líneas con precio negativo / Negative price rows | 2 |
| Líneas con precio cero / Zero price rows | 2,515 |

Una fila es una línea de factura. Los recuentos distintos excluyen valores nulos. Los duplicados se cuentan desde la segunda ocurrencia de una fila idéntica. Una cancelación se identifica por el prefijo C de InvoiceNo. Las cantidades negativas se cuentan por separado. Los importes unitarios están en GBP.

A row is an invoice line. Distinct counts exclude missing values. Duplicates count repeated identical rows after the first occurrence. An invoice prefix of C flags a cancellation. Negative quantities are counted separately. Unit prices are in GBP.

## Tipos y valores faltantes / Types and missing values

| Columna / Column | Tipo / Type | Nulos / Missing | % |
| --- | --- | --- | --- |
| InvoiceNo | string | 0 | 0.0 |
| StockCode | string | 0 | 0.0 |
| Description | string | 1,454 | 0.2683 |
| Quantity | Int64 | 0 | 0.0 |
| InvoiceDate | datetime64[us] | 0 | 0.0 |
| UnitPrice | Float64 | 0 | 0.0 |
| CustomerID | string | 135,080 | 24.9267 |
| Country | string | 0 | 0.0 |

## Estadísticas numéricas / Numerical summary

| Estadística / Statistic | Quantity | UnitPrice (GBP) |
| --- | --- | --- |
| count | 541909.0 | 541909.0 |
| mean | 9.552249547433 | 4.611113626089 |
| std | 218.081157850234 | 96.759853061179 |
| min | -80995.0 | -11062.06 |
| 25% | 1.0 | 1.25 |
| 50% | 3.0 | 2.08 |
| 75% | 10.0 | 4.13 |
| max | 80995.0 | 38970.0 |

## Primeros registros / First records

| InvoiceNo | StockCode | Description | Quantity | InvoiceDate | UnitPrice | CustomerID | Country |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 536365 | 85123A | WHITE HANGING HEART T-LIGHT HOLDER | 6 | 2010-12-01T08:26:00.000 | 2.55 | 17850 | United Kingdom |
| 536365 | 71053 | WHITE METAL LANTERN | 6 | 2010-12-01T08:26:00.000 | 3.39 | 17850 | United Kingdom |
| 536365 | 84406B | CREAM CUPID HEARTS COAT HANGER | 8 | 2010-12-01T08:26:00.000 | 2.75 | 17850 | United Kingdom |
| 536365 | 84029G | KNITTED UNION FLAG HOT WATER BOTTLE | 6 | 2010-12-01T08:26:00.000 | 3.39 | 17850 | United Kingdom |
| 536365 | 84029E | RED WOOLLY HOTTIE WHITE HEART. | 6 | 2010-12-01T08:26:00.000 | 3.39 | 17850 | United Kingdom |

Fuente / Source · [UCI Online Retail](https://archive.ics.uci.edu/dataset/352/online-retail).
