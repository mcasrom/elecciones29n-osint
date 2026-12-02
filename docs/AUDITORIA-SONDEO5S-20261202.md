# Auditoría de sondeos y trackings 29N · 2-dic-2026

**Estado:** read-only. No se ha recalculado ni republicado la media.

## Corte

- `polls_history.csv`: **1.490 filas de partido**.
- **213 olas** si se incluye la serie de medias; **212 olas de sondeo/tracking**.
- **26 encuestadoras**, fechas **2025-09-01 → 2026-11-23**.
- Última ola: **23-nov-2026**, anterior al 29N.

## Clasificación existente

| `kind` | Olas |
|---|---:|
| tracking | **211** |
| standard | **1** |
| average | **1** |

La etiqueta no es fiable: casi todo está como tracking y solo hay **una ola estándar** identificada. No se reasigna sin fuente.

## Muestra, método y campo

- Olas con muestra: **26 de 212**.
- Olas con método: **1 de 212**.
- Olas marcadas `in_average=true`: **1**.
- La ola GAD3 del 22-N tiene muestra 1.501 y campo 16–19 nov, pero **no tiene método** en el CSV.
- 40dB tracking 20-N tiene muestra 2.000 y método online; queda fuera de la media.
- El resto de las últimas 20 olas no tiene muestra, método ni campo.

## Inconsistencia crítica

`web/data/latest.json` declara **29 olas** en la media, pero la auditoría encuentra **solo 1 ola con `in_average=true`**. No se puede confirmar qué observaciones entran realmente en la media. Hasta resolverlo, **la media no debe presentarse como predictiva ni como cierre final**.

## Resultado

- `resultados_29n.json`: **provisional 99,99 %** desde `comparaVoto`.
- Fuente oficial: **403**; API intermediaria: **401**.
- Oficial: **4–7 dic**. No hay sondeos postelectorales.

## Qué falta para una media defendible

1. Revisar las 212 olas y separar estándar/tracking con fuente.
2. Completar muestra, método y campo en las últimas 20–30 olas.
3. Marcar `in_average=false` en todo lo no verificado.
4. Recalcular la media solo con olas estándar verificadas.
5. Si quedan menos de 4 olas, mostrar “sin media suficiente”.
6. Esperar el oficial y medir error después.

## Archivos

- `data/poll_waves_audit.json`: auditoría de las 212 olas.
- `scripts/audit_waves.py`: regenera la auditoría.
