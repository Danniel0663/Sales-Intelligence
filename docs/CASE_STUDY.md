# Sales Intelligence · Caso de portafolio

**Danniel** · [Danniel0663](https://github.com/Danniel0663)

## Español

Un minorista necesita saber cuánto factura después de devoluciones, dónde concentra sus ventas, qué clientes podría priorizar y cómo se compara un pronóstico con repetir la última semana observada. Sales Intelligence convierte un Excel transaccional de UCI en un almacén PostgreSQL reproducible, un informe Power BI de tres páginas y una API REST.

| Decisión analítica | Implementación |
| --- | --- |
| Qué entra al almacén | El ETL verifica el archivo oficial, conserva la fila original como linaje y elimina únicamente repeticiones exactas. La carga usa staging, COPY, una transacción y un bloqueo transaccional para evitar publicar una carga parcial, incluso si se repite. |
| Qué se considera venta | Factura sin prefijo C, cantidad positiva y precio positivo. La devolución exige prefijo C, cantidad negativa y precio positivo. Todo lo demás queda como ajuste para auditoría. |
| Cómo se calcula el importe | Importe de línea = cantidad × precio unitario. Ventas netas = ventas brutas − devoluciones registradas. Se incluye el volumen de clientes sin identificador en los totales comerciales. |
| Cómo se segmenta | Clientes identificados con al menos una venta válida. Recencia desde la última compra al día posterior al último registro. Frecuencia por facturas únicas. Valor monetario por ventas y devoluciones del cliente. El scoring usa rangos por distribución acumulada y conserva empates. |
| Cómo se evita usar datos del futuro | Los últimos 56 días completos se dividen en validación y prueba de 28 días cada una. Cada ventana simula cuatro pronósticos de siete días. Las predicciones de cada semana usan únicamente lo disponible al inicio de esa semana. Entre ventanas se incorporan las observaciones disponibles. |

El ETL cargó **536.641 líneas únicas**: 524.878 ventas, 9.251 devoluciones y 2.512 ajustes. Las ventas netas fueron **£9.748.131,07**. Reino Unido concentró aproximadamente **84,0%** del total neto. Noviembre de 2011 fue el mes de mayores ventas netas observadas (**£1.456.145,80**). Diciembre de 2011 contiene datos hasta el día 9.

De los **4.338 clientes** elegibles para RFM, **2.845** hicieron al menos dos compras y **1.007** se clasificaron como Champions. Sus ventas netas fueron **£5.675.959,40**. Los **392 clientes At risk** combinan un puntaje alto de frecuencia con una recencia baja en el scoring. Estos grupos sirven para priorizar el análisis de retención.

| Pronóstico de siete días | MAE de validación | MAE de prueba | WAPE de prueba |
| --- | ---: | ---: | ---: |
| Referencia semanal | £11.282,33 | £10.835,37 | 22,30% |
| Ridge | £12.034,26 | — | — |
| HistGradientBoosting | £10.598,02 | £11.054,34 | 22,75% |

La selección usa el MAE de validación. El resultado en prueba favoreció a la referencia semanal. El ejercicio tiene un solo año de historial, excluye los días parciales de inicio y fin y conserva ceros en los días intermedios sin registros. El pronóstico del 9 al 15 de diciembre de 2011 es una demostración histórica. El indicador WAPE es el error absoluto total dividido por el total absoluto observado.

**Demostración en entrevista.** Abre la página Ventas en Power BI, filtra Reino Unido y contrasta ese importe con `/v1/sales/countries?limit=1`. Después explica por qué el modelo ganador en validación quedó detrás del método semanal en prueba y muestra los segmentos en el informe.

## English

Sales Intelligence turns the UCI Online Retail workbook into a reproducible PostgreSQL warehouse, a three-page Power BI report, and a read-only API. The ETL retains spreadsheet row lineage, deduplicates exact repeats, and publishes each snapshot atomically. It classifies sales, recorded returns, and other adjustments before aggregating monetary amounts in GBP.

The warehouse retained **536,641** lines and recorded **£9,748,131.07** in net sales. The UK accounted for about **84.0%** of net sales. RFM included **4,338** identified customers with a qualifying purchase. **2,845** made at least two purchases and **1,007** fell into the Champions segment.

A seven-day seasonal baseline, Ridge, and HistGradientBoosting competed on 28 days of validation. Predictions were made sequentially from weekly origins using only information available at each origin. The validation winner recorded **£11,054.34 MAE** on the following 28 days; the seasonal baseline recorded **£10,835.37**. The historical forecast is a reproducible demonstration with one year of data. Profitability is outside the dataset's scope because acquisition costs are unavailable.

[SQL de auditoría / Audit SQL](../sql/03_business_queries.sql) · [Métricas del pronóstico / Forecast metrics](../reports/forecast_metrics.json) · [Datos de origen / Source data](https://archive.ics.uci.edu/dataset/352/online-retail).
