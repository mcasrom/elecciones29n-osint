# Resultados 29N · plan A+C

## Estado de fuentes (29-nov-2026, 21:38 CET)

- **Web oficial:** `https://resultados.29neleccionesgenerales.es/` → **403** desde el servidor.
- **API no oficial:** `https://api.generales29n.com/v1/congreso-2026-11/manifest.json` → **401** sin `X-Api-Key`.
- **API oficial de descargas:** solo para medios autorizados, con credenciales propias; no hay dominio base público ni acceso disponible.
- **JEC / Interior:** 403.

## A · Snapshots oficiales cada 30 min

El gráfico es viable, pero el dato se captura a mano desde un navegador con acceso a la web oficial:

1. Abrir la web oficial.
2. Copiar `participacion`, `escrutado_pct`, `diputados` y `votos`.
3. Añadir `fuente_url` y hora de corte en `data/entrada_resultados.csv`.
4. Ejecutar `scripts/import_resultados.py` y `scripts/run_daily_server.sh`.
5. La página de noche electoral muestra el último corte; la evolución se guarda por snapshot, no se suma.

**Regla:** provisional, con fuente y corte. Nunca exit poll como resultado.

## C · Watchdog cada 30 min

`scripts/resultados_watch.py` está activo por cron de 21:00 a 23:59 del 29 y de 00:00 a 02:59 del 30.

- Comprueba la web oficial y la API intermediaria.
- **No ingiere ni publica** datos.
- Si una fuente deja de dar 403/401, se revisa antes de activar la importación.
- Estado en `data/resultados_source_status.json`.

## Por qué no hay automatización oficial ahora

La web oficial bloquea al servidor y la API de descargas exige credenciales de medio autorizado. Un cron de ingesta fallaría cada 30 min. No se usa la API de un tercero como si fuera oficial: si se usa, se cita como intermediario y se mantiene “provisional”.

## Mejor opción

**A+C:** snapshots manuales oficiales + watchdog automático + gráfico generado desde snapshots. La automatización completa queda condicionada a que una fuente autorizada responda de forma estable.
