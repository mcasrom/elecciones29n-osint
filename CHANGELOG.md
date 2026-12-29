# Changelog

## 0.12.1 — 2026-12-07

- **CIS 3586 · contexto preelectoral**: nueva ficha `/contexto-cis-3586.html` con campo (30-oct → 11-nov-2026), 8.044 entrevistas, ámbito nacional, CATI, error ±1,1 %, intención de voto C2R y enlaces al PDF/Excel del CIS.
- **Separado de la media**: el estudio se publicó el 3-dic, después del 29N. No entra en la media congelada, no se usa para el postelectoral y no se convierte en escaños ni provincias.
- **Datos**: `data/cis-3586-2026.json`, con `used_in_frozen_average: false`, `used_for_official_results: false` y nota de microdatos.
- **Enlaces**: nav, portada, `/comportamiento.html`, `/fuentes.html`, sitemap y `llms.txt`.
- **Tests**: 3 nuevos para metadatos, valores y fuente; validación del sitio actualizada.

## 0.12.0 — 2026-11-17

- **Corrección de etiquetas**: `SUMAR` deja de mostrarse como candidatura de 2026.
  La candidatura es **Frente Amplio**; **Sumar** queda solo como resultado
  histórico de 2023.
- **Agregado retirado**: no se publica media de Frente Amplio mientras se
  resuelven las discrepancias de la auditoría. Se muestran 15 observaciones
  individuales con etiqueta, casa, fecha, fuente y estado.
- **Auditoría**: `data/auditoria_sondeos_20261117.csv`; 15/15 etiqueta
  Frente Amplio; 2 discrepancias de valor entre compiladores.
- **Datos públicos**: `latest.json` y `robustez.json` dejan fuera el agregado
  de SUMAR; `n_polls=15`, `n_houses=11`, `sample_pct=0`, último sondeo 15-N.
- **Histórico intacto**: los resultados de 2023 siguen etiquetados como
  «Sumar (2023)»; no se reescribe el pasado.

## 2026-10-28

- **Alertas 29N**: el aviso distingue “nuevo sondeo”, “recalculo por ventana”
  (cuando `n_polls` baja) y “recalculo de la media” sin sondeo nuevo. Evita
  presentar una salida de la ventana de 14 días como una encuesta nueva.
- **Purga Cloudflare**: restaurado `/home/deploy/scripts/cf_purge.sh` y probado
  `purge True []` para `pruebapublica`. La clave queda en un fichero `600`
  fuera del repo; `run_daily_server.sh` ya puede purgar tras el deploy.
- **Un solo publicador**: desactivados los timers locales `elecciones29n.timer`
  y `elecciones29n-refresh.timer`; el servidor (06:15 y 14:15/20:15) es el
  único que publica. Evita builds competidores y `status.json` divergentes.
- **Dedup del watcher**: `watch_sondeos.py` deduplica por URL y título
  normalizado. El candidato de La Razón/NC Report del 26-oct era la misma pieza
  ya importada; queda marcado como duplicado.

## 0.11.1 — 2026-10-26

- **Sondeos del 26-oct cargados**: Sigma Dos/El Mundo (PP 30,6 · PSOE 26,1 · Vox 19,9; n=3.122), SocioMétrica/El Español (32,1 · 27,0 · 18,6; tracking 3.223), NC Report/La Razón (32,9 · 25,8 · 19,0; n=1.000) y Ateneo del Dato/elDiario (31,1 · 27,6 · 19,8; n=2.000; publicado 25-oct).
- **Fusión de históricos**: se recupera el ElectoPanel del 25-oct que estaba solo en el servidor. La media pasa a **9 sondeos / 7 casas**, con PP 30,4 · PSOE 27,3 · Vox 19,1.
- **Actualización automática**: `scripts/refresh_polls.sh` (14:00/20:00) solo reconstruye si cambia el histórico; `scripts/watch_sondeos.py` deja los titulares de prensa en una cola de revisión, sin publicar tablas parciales.
- **Fix**: `add_poll.py` comprueba la suma del sondeo, no la suma de todas las casas del mismo día.
- **Timer**: `systemd/elecciones29n-refresh.{service,timer}` en local y cron `14:15/20:15` en el servidor; ambos solo publican si cambió el histórico.
- **Datos**: Ateneo se carga con los partidos publicados y el residual en `Otros`; los medios que solo dan PP/PSOE/Vox no se usan para inventar el resto.

## 0.11.0 — 2026-10-23

- **Hemiciclo simulado (`/hemiciclo.html`)**: 350 escaños por fecha de sondeo, con D'Hondt nacional (umbral 3%, solo partidos estatales) sobre la media ponderada de 14 días. Selector de fecha, bloques PP+VOX / PSOE+Sumar+Podemos, tabla por partido, serie completa, método y límites. Enlace en la nav principal, en la pestaña Congreso y en el sitemap.
- **Sin falsa precisión**: una entrada por fecha con sondeo, más la foto de hoy; no se interpolan días. Si la ventana no reúne cuatro sondeos, se marca «base corta». La página repite que no es una proyección ni la composición real del Congreso, que no incluye territoriales y que no simula el Senado.
- **Datos**: `latest.json.hemicycle` con fecha, ventana, sondeos, casas, escaños, bloques y mayoría. Cada entrada suma 350; el validador y el canario lo comprueban.
- **Blackout**: `/hemiciclo.html` también se retira del 24 al 28 de noviembre; el validador y el canario verifican el aviso.
- **Electomanía**: el hemiciclo no usa ni atribuye los escaños publicados por la casa; es una simulación propia sobre la media de voto agregada y se identifica como tal. Los escaños publicados quedan para una capa separada con fuente y enlace.
- **Tests**: 107 (4 nuevos: 3 de agregado y 1 de build).

## 0.10.6 — 2026-10-23

- **Electomanía autoriza por escrito** (23-oct-2026) el uso de los datos en abierto del ElectoPanel (voto y escaños), histórico incluido y sin coste, con «Fuente: Electomanía» y enlace a cada pieza.
- **Atribución por pieza**: la tabla de últimas casas (portada y `/robustez.html`) enlaza cada fila a su artículo original; se añade `url` a `house_latest`.
- **Sin escaños recalculados en la capa de sondeos**: se usan los escaños publicados por Electomanía; la media no los deriva. La simulación de bloques se publica aparte y etiquetada (ver 0.11.0).
- **Tests**: 103 (nuevo test de enlace por pieza).

## 0.10.5 — 2026-10-23

- **Autochequeo de privacidad**: la política se ajusta a lo que hace el servicio: responsable y contacto, versión del consentimiento (`2026-10-23-v1`), retención de logs (14 días) y copias (30 días), y encargados con enlaces a los DPA de Resend y Cloudflare (SCC/DPF).
- **Baja con minimización**: al darse de baja se borran página, UTM y referrer; solo quedan email y fecha en la lista de exclusión. El alta guarda la versión del consentimiento.
- **Límites declarados**: autochequeo técnico, no dictamen jurídico; si hay actividad económica, faltarían los datos de la LSSI.

## 0.10.4 — 2026-10-23

- **Doble opt-in a prueba de escáneres**: `GET /api/confirm` y `GET /api/unsubscribe` ya no cambian el estado; muestran una página con botón y la acción exige `POST`. Un prefetch del correo (Outlook, antivirus, proxy) no puede confirmar ni dar de baja por su cuenta.
- **CSP del servicio**: `form-action 'self'` para permitir el formulario de confirmación.
- **Copia de seguridad**: el build diario guarda `data/subs.db` en `~/backups/elecciones29n/` (30 días, permisos `0600`).

## 0.10.3 — 2026-10-23

- **Aviso por correo**: formulario en portada, robustez, territorio y fichas provinciales; **doble opt-in** y baja en un clic. Guarda solo email, estado, fecha, página, UTM y host del referrer; sin cookies ni IP. Retención de pendientes: 30 días.
- **API**: `POST /api/subscribe`, `GET /api/confirm`, `GET /api/unsubscribe` y `GET /api/health` en `scripts/subs_api.py` (puerto 3031, PM2 `elecciones29n-api`, SQLite `data/subs.db`, rate limit y `RESEND_DRY_RUN` para pruebas).
- **Privacidad**: `/privacidad.html` con responsable, finalidad, base jurídica, conservación, Resend y derechos; enlazada en nav, pie y formularios.
- **Medición**: `scripts/subs_report.py` agrega altas por fuente, página, UTM, referrer y día, sin PII.
- **Resultados 2023**: orden estable por escaños, votos y partido (antes cambiaba entre builds por empate).
- **Operación**: el build diario verifica `/privacidad.html`; el canario comprueba la página y `/api/health`. 102 tests.

## 0.10.2 — 2026-10-23

- **Blackout 24–28 nov**: no se conserva la media congelada. La portada, `/robustez.html` y `/novedades.html` pasan a un aviso legal; se retiran `data/latest.json`, `data/robustez.json` y `og-robustez.png`; el canario y el validador verifican que no queden publicados. El 29 se restablece.
- **Portada**: la brecha PP–PSOE muestra también la media sin CIS (`+5.2`). La simulación D'Hondt se etiqueta como «bloques» y advierte de que solo incluye partidos estatales: ERC, Junts, EH Bildu y PNV no se simulan y su ausencia infla PP/PSOE; no es la composición real del Congreso.
- **Operación**: `needs.py` y la auditoría detectan el blackout y no generan falsos avisos por falta de `latest.json`. 94 tests.

## 0.10.1 — 2026-10-23

- **Ventana por fecha, no por hora**: la media usa 14 días naturales contando hoy (y 45/90 en sus ventanas). Un sondeo del día 14 ya no entra a las 23:00 y desaparece a las 08:00; el peso por recencia también se calcula en días naturales. Test de invariancia 08:00/23:00.
- **Frente Amplio → SUMAR**: ElectoPanel del 18-oct publica «Frente Amplio … 4,9 %»; el parser solo buscaba «Sumar» y la fila se descartaba (suma 87,3). Se mapea FA a SUMAR, se amplía la ventana de captura de la cifra y se backfilla la fila (suma 92,2).
- **Sin doble conteo territorial**: ERC, Junts, Bildu y PNV salen de la tabla principal (en Onda Cero ya están dentro de «Otros») y se publican aparte. La tabla muestra su suma y distingue casas de 45 d y de 14 d; `latest.json` añade `table_sum`, `n_houses_window`, `n_houses_recent` y `sample_n`.
- **Etiquetas y auditoría**: «Datos suficientes/frágiles/insuficientes»; la muestra se lee como «3/9 con muestra (12.291 encuestados)». `audit_datos.py` exige 90–110 en sondeos tracking, comprueba la suma de la tabla y las casas de la media. 93 tests y 233 comprobaciones offline.

## 0.10.0 — 2026-10-22

- **Peso de cada sondeo**: la portada indica cada día qué casa concentra el peso de la media; `/robustez.html#peso` publica el reparto completo (cuota por casa y por sondeo, muestra y fecha). El peso combina recencia y √n, y una cuota alta avisa de que la media sigue a esa casa.
- `latest.json` y `robustez.json` incluyen `weights` (casas y sondeos).
- Metodología: corregidas dos etiquetas HTML mal cerradas y enlazado el reparto diario.

## 0.9.0 — 2026-10-22

- **Circunscripciones**: corregido el escaño marginal. La «primera candidatura sin escaño» ya no es el siguiente cociente (que podía tener escaño); el margen son los votos adicionales mínimos para obtener uno, recalculando D'Hondt y el umbral del 3 %.
- **Fuente oficial**: los resultados provinciales se atribuyen al Ministerio del Interior (XLSX oficial, CC BY 4.0, actualización 2024-01-01) en fichas, índice y JSON; se retira «archivo facilitado».
- **Plural**: «1 diputado» / «N diputados» en títulos, descripciones y tarjetas.
- **Sondeos**: la FAQ y las fuentes aclaran Onda Cero, Electomanía y CIS; se declara que no se reutilizan tablas, gráficos ni bases de terceros.
- **Portada**: «serie completa» pasa a «últimos 90 días», que es la ventana real de la serie.
- **Novedades**: página `/novedades.html` generada desde este changelog, con enlace en la navegación y el pie.

## 0.8.5 — 2026-10-18

- **Navegación**: `Factores` y `Comportamiento` pasan a la barra común de todas las páginas (antes solo estaban en el submenú de la portada).

## 0.8.4 — 2026-10-18

- **Auditoría de datos reproducible** (`scripts/audit_datos.py`): **202 comprobaciones, 0 fallos críticos** (offline + online). Verifica sondeos, censo, participación, territorio, M4, M5, etiquetas de UI y fuentes (Onda Cero/CIS/Electomania).
- `check.sh` ejecuta la auditoría offline; `docs/AUDITORIA-DATOS.md` documenta alcance y límites.

## 0.8.3 — 2026-10-18

- **SEO**: JSON-LD por página (`Dataset` en participación, territorio, M5 y M4; `WebPage` en método/fuentes/límites/apoyo/acerca) en vez del Dataset de sondeos en todas.
- **`favicon.ico`** (Googlebot-Image pedía `/favicon.ico` y daba 404).
- Validador: comprueba JSON-LD por página y `favicon.ico`; canario incluye favicon.
- Auditoría de sitemap/indexado: 13 URLs, todas 200 con Googlebot; Googlebot/Bingbot/Applebot rastrean. Nuevas páginas pendientes de recrawl/GSC.

## 0.8.2 — 2026-10-18

- **Anexo de transparencia meteorológico** en `/factores.html`: tabla nacional por elección (16 filas) en un `<details>` colapsable, con descarga JSON/CSV nacional y CSV provincial. Sin mapa ni cambios en la portada.

## 0.8.1 — 2026-10-18

- **Auditoría de métricas**: `metrics.py` como fuente única (MA 14 d, resumen de tarjeta, periodo).
- Fix: la tarjeta de Evolución usaba el **último sondeo** (CIS) y un delta contra el primer sondeo de otra casa. Ahora cifra y delta son **MA 14 d**; periodo real.
- Tests (`test_metrics.py`) y validador recalculan la MA y el periodo desde `latest.json`.

## 0.8.0 — 2026-10-18

- **M4 v1**: voto declarado en 2023 por **edad, sexo e ideología** (CIS 3582, n=5.025), base de votantes a partidos, **N ponderado** y **celdas n<30 suprimidas**.
- Página `/comportamiento.html` con tablas, fuente y límites; JSON/CSV abiertos.
- Corrección de la agregación de «Otros» y de la normalización a voto a partidos.

## 0.7.0 — 2026-10-18

- **Onda Cero**: 94 sondeos de 14 casas integrados como fuente secundaria (sondeos individuales, no su promedio; fecha de publicación).
- **CIS**: barómetros de septiembre (n=4.042) y octubre (n=5.025) añadidos a mano con PDF y muestra.
- **Contraste por casa**: última encuesta de cada casa en 45 días con peso igual (14 casas), frente a la media por sondeo.
- Normalización de nombres (`Podemos`/`PODEMOS`, `Bildu`/`BILDU`, `Junts`/`JUNTS`); `n_polls` cuenta sondeos, no fechas.
- «Otros» se excluye de KPIs, gráficos y simulación; se mantiene en la tabla.

## 0.6.0 — 2026-10-18

- **M5 v1**: meteorología × participación con panel provincia × elección (806 obs, 16 elecciones), AEMET OpenData y OLS con efectos fijos y SE agrupados.
- Resultados en `/factores.html` y `data/m5-results.json`: asociación negativa modesta; en 2004–2023, −0,041 pp/mm (p=0,007). Sin afirmación causal.

## 0.5.0 — 2026-10-18

- **Datos provinciales**: 16 elecciones × 52 provincias; participación 1977–2023 con selector y comparación con la media nacional.
- **Votos↔escaños 2023** en `/territorio.html`, con índice de Gallagher y aviso CERA.
- **PWA**: aviso de nueva versión con Recargar/×; el cierre se recuerda por versión y pestaña. Fix: `[hidden]` ya no queda anulado por CSS.
- `ingest/congreso.py` y `data/raw/elecciones-congreso.xlsx` como fuente reproducible.

## 0.4.0 — 2026-10-18

- **PWA-lite**: manifest, iconos, service worker network-first y aviso de nueva versión.
- **Observatorio**: censo (INE), participación (JEC), territorio (BOE) y página de factores.
- **Sondeos**: media ponderada, mediana, salud de la muestra y alta manual (CSV/comando).
- **Documentación**: método, fuentes, rutina semanal, noche electoral y registro de fuentes.
- **Calidad**: staging + validación + swap atómico + canario en vivo; 34 tests.
- **Versión en el pie** y `version.json` público.

## 0.3.0 — 2026-10-17

- Agregado de sondeos con rango, evolución, Congreso y Senado.
- SEO: sitemap, robots, OG, JSON-LD, FAQ e IndexNow.
- Tema claro/oscuro y aviso de datos desactualizados.

## 0.2.0 — 2026-10-17

- Ingesta real de Electomania, blackout electoral y primeros tests.

## 0.1.0 — 2026-10-17

- MVP: ingesta, agregado, build estático y despliegue.
