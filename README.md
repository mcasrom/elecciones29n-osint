# Observatorio electoral 29N

**Sondeos con rango, censo, participación y territorio.** Datos abiertos, método público y ninguna cifra que el dato no sostenga.

[![En vivo](https://img.shields.io/badge/en%20vivo-elecciones29n.pruebapublica.com-ff5a1f)](https://elecciones29n.pruebapublica.com/)
[![Licencia](https://img.shields.io/badge/licencia-AGPL--3.0-3ddc97)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.12-8ec5ff)](https://www.python.org/)
[![Versión](https://img.shields.io/badge/versi%C3%B3n-0.12.1-ff5a1f)](CHANGELOG.md)

---

## Qué es y qué no es

**Es** un observatorio que reúne cinco capas del proceso electoral:

| Capa | Pregunta | Dato |
|---|---|---|
| Sondeos | ¿Qué dicen las encuestas publicadas? | media móvil + rango mín–máx |
| Censo | ¿Quién puede votar? | INE · Oficina del Censo Electoral |
| Participación | ¿Quién vota y cómo ha cambiado? | JEC, 1979–2023 |
| Territorio | ¿Cómo se traduce el voto en escaños? | BOE · RD 806/2026 + LOREG |
| Estructura | ¿Cuánto cuesta un escaño y qué márgenes había? | censo 2026 + resultados 23-J |

**No es** un pronóstico, ni una estimación propia de intención de voto, ni una
proyección de escaños. El rango no es un intervalo de confianza: es la
dispersión observada entre los sondeos incluidos. La incertidumbre va en el
dato, no en una nota al pie.

La portada tiene **dos vistas**:

- **Vista rápida** (primera visita): KPIs, rango, robustez, “qué no dice” y enlace a metodología.
- **Vista completa**: agregado, evolución, Congreso, Senado y resto de módulos.
- Conmutador visible; `?vista=rapida` y `?vista=completa`; la preferencia se recuerda.

## Pre-registro y calibración post-electoral

- **Pre-registro:** `data/pre_registro.json` v1.1, registrado el **3-nov-2026**.
- **Congelación de métricas:** **13-nov-2026 23:59**; después no se cambian partidos, bloques ni definiciones.
- **Corte de datos:** **23-nov-2026 23:59**, antes del blackout.
- **Foto final:** se crea en el build de cierre del **23-nov 23:50**, con SHA-256, y no se sobrescribe después.
- **Métrica:** MAE y sesgo de PP, PSOE, VOX, **Frente Amplio** (clave interna `SUMAR`), ERC, Junts y PNV; error del gap PP-PSOE y de los bloques PP+VOX / PSOE+Frente Amplio+Podemos. No se evalúan escaños.
- **Página:** `/postelectoral.html`; pendiente hasta el escrutinio oficial.

La congelación es de **reglas**, no de datos: los sondeos siguen entrando hasta el **23-nov** y la media se actualiza; lo que no cambia es la definición con la que se evaluará después.

## Archivo congelado y reactivación

- Durante el **24–28-N** no se publican ni actualizan sondeos, medias ni escenarios.
- El **archivo histórico** sigue visible con un banner de **“Archivo congelado · publicado antes del 24-N”**. Es una decisión de prudencia editorial, no una obligación expresa de borrado.
- Se pausan los crons de ingesta, build, refresh, alertas y tracking.
- **29-N, 20:30 UTC (21:30 CET)**: `scripts/reactivar_29n.sh` restaura los crons, reconstruye el sitio normal, retira el banner y actualiza datos y agregado.
- La evaluación post-electoral usa `data/polls_history.csv` y los resultados oficiales; el histórico no se pierde.

## Accesos y auditoría de uso

- **`scripts/accesos_29n.py`** agrega por día **humano / dueño / IA gente / bots / IA crawler / API / interno**, sin guardar IPs en claro.
- Base local: `data/accesos_29n.db` (ignorada por Git). **Cron diario 07:10 UTC**: informe de ayer al Telegram del dueño; alerta si hay **0 humanos** o los bots superan **3× la mediana de 7 días**.
- **Semanal (viernes 07:30):** `scripts/accesos_29n.py --week --tg`. Distingue **estricto diario** (≥2 páginas/día) de **estricto recurrente** (≥2 páginas y ≥2 días). Corte 11–17 nov: **866 IPs humanas, 131 estrictas, 13 recurrentes, 8 dominios externos**. El objetivo de 20 solo se cumple con la definición amplia; con recurrencia queda en 13.
- **GSC es manual:** no se automatiza. El aviso del 18-nov mezclaba assets (`sw.js?v=...`, JSON/CSV) con páginas. Se eliminó el `?v=` del service worker y `robots.txt` bloquea `/data/`, `/sw.js`, `/version.json`, `/manifest.webmanifest` y `/cambios.xml`. Los `noindex` de `/embed/*` son intencionados. Detalle: [`docs/GSC-29N.md`](docs/GSC-29N.md).
- No se envía al canal público: son métricas internas. La clasificación distingue a **ChatGPT-User/Claude-User** (alguien pidió abrir el enlace) de los crawlers de IA.
- **Límite:** nginx conserva 14 rotaciones. El corte del **14-nov** cubre **31-oct → 14-nov**; los días 17–30 de octubre no se pueden reconstruir.
- Foto 31-oct→14-nov: **2.549 peticiones humanas (10,9 % del total; 18,1 % excluyendo dueño e interno)**, **1.794 IPs únicas**, **48 repiten en ≥2 días**, **349 IPs únicas con ≥2 páginas en algún día (396 IP-día)**; 9.535 bots, 1.215 IA crawler, 2.200 dueño, 7.051 interno. No se usa para afirmar “lectores únicos” verificados.
- **Tarjeta social:** `campaign_digest.py` está activo (08:00, 9–23 nov) y encola infografía si cambia la media; **no** vigila cambios de escenarios ni de detalles de páginas. La tarjeta manual `publish_e29n_card.py` sigue pendiente.

## Sociología del electorado

- **Working paper:** https://elecciones29n.pruebapublica.com/comportamiento.html
- Lee el **voto declarado de 2023** por edad, sexo e ideología (CIS 3582), no el voto de 2026.
- Añade la **indecisión agregada** del CIS 3584 (15,8 % no sabe · 2,3 % no contesta) y una matriz de límites.
- **No calcula** fidelidad 2023→2026, perfil del individuo indeciso ni trasvases: no hay panel/microdatos enlazados.
- El enlace está en la navegación secundaria como **Sociología** y en `/electorado.html`.
- **Sprint B** (después del 29N): ver `demo/SPRINTS-PENDIENTES.md` §0.-29N-SOCIOLOGIA-B.

## P0 3-nov-2026

- **AVE:** reincorporado como contexto con fuente oficial del **112 de Castilla-La Mancha** (2-nov-2026): **69 fallecidos**, no 68. No entra en la media ni se usa para atribuir tendencia.
- **Blackout 24–28 nov:** no se publican nuevos sondeos, medias, escenarios ni proyecciones. El **archivo histórico queda visible con banner de congelado**, no se borra. Los crons de ingesta, build, refresh, alertas y tracking quedan pausados; `scripts/reactivar_29n.sh` los restaura y reconstruye el sitio el **29-nov a las 20:30 UTC**. La foto pre-electoral se congela antes, el **23-nov a las 23:50**.
- **D'Hondt nacional:** fuera de la portada. Un distrito único de 350 escaños asignaba todo a cuatro partidos y producía «otros: 0»; `/hemiciclo.html` queda como material de método con aviso.
- **Pesos:** topes de **25 % por casa** y **40 % por fuente cuando hay grupos suficientes**. Con pocas fuentes el tope puede no ser aplicable; la web publica la concentración observada (a 9-nov, Electomanía **71,3 %** de la fuente) y la muestra con aviso. Se mantiene una entrada por casa y oleada.
- **Contador de días:** a 9-nov quedan **20 días al 29N** y **15 al blackout** (24-nov).
- **Sin CIS:** columna de sensibilidad a **45 días** (incluye el CIS del 14/10 en la ventana de contraste, sin usarlo en el cálculo). La media principal no cambia.
- **CIS 3584 (preelectoral):** macroencuesta de **45.074 entrevistas** (7–30 oct, publicada 12-nov) en tarjeta propia de `/robustez.html`; **no entra en la media** porque usa Frente Amplio y una ERC-Podemos conjunta. Incluye contraste descriptivo CIS vs media 14 d (PSOE/PP/VOX) y PP+VOX máximo. JSON/CSV en `/data/cis-3584.json` y `.csv`. El estudio 3582 sigue siendo el barómetro usado para M4. **Indecisos:** 15,8 % no sabe, 2,3 % no contesta y 1,7 % no votaría; no se reparten proporcionalmente ni se interpretan como voto oculto. Página específica: `/cis-3584-indecisos.html` (canonical, OG y `NewsArticle`).

**Vigilancia diaria:** `scripts/watch_tracking.py` (cron 13–27 nov, 07:00 CET) avisa por Telegram de nuevos sondeos y posibles microdatos; no importa nada automáticamente.

**Estado de datos a 22-nov-2026:** **23 sondeos**, **12 casas**, último sondeo estándar **21-N**. Media: PP **31,24**, PSOE **27,42**, VOX **18,97**, Sumar **6,57**; diferencia PP-PSOE **3,82**. El registro separado de trackings tiene **6 entradas**, incluidas **40dB 21-N** y **SW Demoscopia 21-N**. **Sociométrica 21-N** se incorporó como sondeo estándar.

**Casas canónicas y dedup:** `IMOP Insights` se une a `IMOP` y `Celeste Tel` a `Celeste-Tel`; una fila por casa/día, eligiendo la fuente con más partidos. La ventana queda en **23 sondeos efectivos y 12 casas** a 22-nov. La tabla de robustez muestra **media ponderada** y **media simple**; la media principal no cambia de fórmula.
- **Gráfico duplicado:** retirado de «Agregado»; queda uno en «Evolución».
- Auditoría completa y P1 pendiente: [`docs/AUDITORIA-20261103.md`](docs/AUDITORIA-20261103.md).

## Escenarios: congelados y con límite declarado

La página `/escenarios.html` mantiene la foto del **5-nov-2026** (12 sondeos,
8 casas) y su aviso de swing uniforme. La auditoría **E0** detectó que el
generador `seat_model.py`/`backtest.py` no está en el repositorio actual, así que
el Monte Carlo no se puede reproducir ni actualizar sin reescribirlo. Hasta
entonces no se publica una foto nueva ni se presenta el rango p10–p90 como
probabilidad. Informe: [`docs/AUDITORIA-INCERTIDUMBRE-20261105.md`](docs/AUDITORIA-INCERTIDUMBRE-20261105.md).

## Fuentes y criterio de incorporación

La media incorpora sondeos con **casa, fecha, tabla completa y URL**. La muestra se usa cuando la fuente la publica y se marca como no consta cuando falta; no se inventa. El resto se usa para descubrir o contrastar, nunca como dato automático:

- **Demócrata / Sigma Dos** — revisión manual; el sitio devuelve 403 al servidor.
  No se incorpora sin la ficha primaria.
- **PolitPro** — agregador JS; solo contraste/descubrimiento.
- **40dB / El País** — encuesta del 9-nov verificada en ficha individual; entra sin muestra declarada. El informe de febrero se usa solo como formato y metodología.
- **GAD3 / ABC** — encuesta del 9-nov; **5,0 %** de Frente Amplio según la fuente primaria GAD3/Datawrapper. El artículo dice 6 escaños y el gráfico 5; se usa el voto 5,0 % y se documenta la diferencia. Sin muestra declarada.
- **Sociométrica / Electomanía** — encuesta del 21-N incorporada como sondeo estándar (PP 32,5 · PSOE 28,5 · VOX 18,8 · Sumar 5,9; resto en Otros). Sin muestra/método enlazados.
- **Wikipedia EN** — índice de descubrimiento (CC BY-SA); la cifra se contrasta
  siempre con la fuente original.

La cola de revisión está en `data/candidatos_sondeos.csv`. El canal específico
del proceso es **Hub Electoral | Prueba Pública**
(`@electoraldatahub.bsky.social`). El publicador selecciona esa cuenta por
publicación con `--account electoralhub`; no cambia la cuenta general. Sus
credenciales no están en el repositorio.

## Módulos publicados

- `/` — Agregado, evolución, Congreso (sin simulación de escaños en portada) y Senado.
- `/hemiciclo.html` — **material de método**: D'Hondt nacional por fecha, con aviso de que no es un reparto real (asigna «otros: 0» y deja fuera a los territoriales). No se usa como titular ni se publica en la portada; la pestaña se etiqueta **Hemiciclo (límites)**.
- `/en.html` — **resumen mínimo en inglés**: media, rango, límites, método, datos y enlaces. `hreflang` es/en; el resto del sitio sigue en español.
- `/competitivas.html` — **52 provincias por margen oficial 2023** entre los dos primeros, con escaños, diferencia y participación. Contexto factual, no proyección.
- `/mayorias.html` — **calculadora de mayorías** sobre el hemiciclo simulado: suma de escaños, umbral 176 y presets. No predice pactos ni investidura.
- `/postelectoral.html` — **calibración post-electoral**: pendiente hasta el escrutinio; comparará media pre-electoral, resultado oficial, MAE, sesgo, partidos y bloques. No compara escaños.
- `/embed/medias.html`, `/embed/robustez.html`, `/embed/hemiciclo.html` — **paneles incrustables** con atribución; ejemplos iframe en sus páginas y en `/fuentes.html`.
- `/aviso.html` — **landing de avisos**: un correo solo cuando cambia la media o el hemiciclo; doble opt-in y baja en un clic.
- `/prensa.html` — **kit de prensa**: titular canónico (media ponderada + rango), cifras, método, cita, contacto y enlaces a datos/embeds.
- `/electorado.html` — Censo 29N: total, CER/CERA, edad y sexo, provincias y nuevos electores.
- `/claves.html` — **seis tarjetas** para leer el 29N sin pronóstico: voto exterior, electores nuevos, voto sin escaño, edad, **electores por escaño** y **CERA/nuevos electores frente al margen del último escaño de 2023**. La sección «Estructura del sistema» separa el coste de escaño del voto ponderado y no proyecta 2026. La tarjeta 05 tiene OG propia (`og-claves-malapportionment.png`) para difusión.
- **Infografía de resumen:** `gen/gen_infografia_29n.py` genera **2400×1350** + variante **1200×627** con media, rango, bloques, líderes y límites; los bloques son **voto**, no escaños. `campaign_digest.py` la regenera si cambia un parámetro relevante y publica en **Mastodon/Bluesky/Telegram**; **X y LinkedIn** quedan como texto manual para el dueño.
- `/participacion.html` — Participación nacional 1979–2023 y **provincial 1977–2023** (selector + comparación con la media nacional).
- `/territorio.html` — 350 escaños, 52 circunscripciones, electores por escaño y **votos↔escaños 2023 con índice de Gallagher**.
- `/mi-circunscripcion.html` — **buscador municipio → provincia**: escaños, censo, participación y resultado de 2023. No hay media provincial inventada; enlaza a la ficha y a la calculadora D'Hondt.
  - **Fase 2:** sliders D'Hondt, vivienda (430 municipios) y población municipal INE (7.983) ya integrados; «sin dato» en el resto. Ver `docs/SPRINT-MI-CIRCUNSCRIPCION.md`.

- `/circunscripciones.html` — **52 fichas provinciales** con histórico oficial 2019/2023, escaño marginal y calculadora D'Hondt; **OG 1200×630 propio por provincia**; acceso desde la **nav principal y la portada**. Detalle técnico en [`README-circunscripciones.md`](README-circunscripciones.md).
- `/factores.html` — Factores y participación: día/festivo, meteorología (M5) y **resultados v1**.
- `/comportamiento.html` — **M4 v1**: voto declarado en 2023 por edad, sexo e ideología (CIS 3582, n=5.025), con n por celda y celdas n<30 suprimidas.
- `/contexto-cis-3586.html` — **CIS 3586 · contexto preelectoral**: ficha separada del estudio, sin entrar en la media congelada ni en el postelectoral; PDF/Excel y límites.
- `/contexto-cis-3586.html` — **CIS 3586 · contexto preelectoral**: ficha separada del estudio, sin entrar en la media congelada ni en el postelectoral; PDF/Excel y límites.
- `/noche-electoral.html` — Qué se publica el 29N, cuándo y con qué fuente.
- `/metodologia.html` y `/fuentes.html` — Método, fuentes, catálogo de datos y licencias.
- `/privacidad.html` — Datos del aviso por correo, finalidad, conservación y derechos. Sin cookies.

## Datos abiertos y reproducibilidad

- `web/data/latest.json` y `web/data/robustez.json`: agregado y robustez.
- `web/data/status.json`: build, commit, fuentes y **hashes SHA-256** de los ficheros publicados.
- `data/pre-registro.json`: métricas y reglas fijadas antes de la campaña, con corte de métricas y de datos.
- `data/changelog.json`: historial de builds/datos (máximo 100 entradas).
- `/data/v1/latest.json`, `/data/v1/robustez.json`, `/data/v1/status.json` y `/data/v1/schema.json`: contrato versionado y esquema.
- `scripts/reproduce.sh`: reconstruye con el CSV y los datos actuales y devuelve los hashes. El cálculo es **determinista** (D’Hondt y ponderación); no usa semilla. Para reproducir un build histórico hay que congelar antes el CSV y los JSON de entrada.
- `scripts/reproduce_check.sh`: reconstruye y compara `latest.json` y `robustez.json` **ignorando sellos de tiempo**; falla si cambia una cifra.
- `scripts/run_daily_server.sh` ejecuta `audit_datos.py` **después del build y antes de publicar**; si falla, restaura `web_prev` y no toca `/var/www`.
- La **concentración efectiva** ya se publica en `latest.json`/`robustez.json` como `weights.effective_sources` y `weights.effective_houses`.
- En **blackout** (24–28 nov), los JSON y OG retirados responden **410**; el service worker no cachea `/data/` ni `.json`.
- `scripts/archive_check.py`: comprueba si hay instantáneas en Archive.org (0 sin capturas, 1 con capturas, 2 consulta incompleta).
- **Sección EN**: `/en.html`, `/en/method.html`, `/en/hemicycle.html`, `/en/robustness.html`, `/en/competitive.html`, `/en/majorities.html`, `/en/limits.html`, `/en/data.html`, `/en/post-election.html`; nav propia y `hreflang` recíproco.

## Email segmentado por provincia

`scripts/newsletter_provincia.py` genera un resumen semanal con bloque provincial a partir de la página de alta (`/circunscripcion/<slug>.html`). No guarda una provincia nueva. Uso seguro:

```bash
python3 scripts/newsletter_provincia.py --dry
python3 scripts/newsletter_provincia.py --test tu@email --province madrid
```

`--send` envía a confirmados; no hay cron y **no se envía a la lista sin OK**. Detalle en [`docs/CAMPANA-29N.md`](docs/CAMPANA-29N.md).

## Parte matinal de campaña


`scripts/campaign_digest.py` aplica el calendario social: **pizarra lunes y viernes a las 08:00 (9–23 nov)** y **posts solo por evento**. Genera la infografía y publica automáticamente en **Mastodon/Bluesky/Telegram**; **X y LinkedIn** se remiten al dueño para copiar. Sin evento ni pizarra, silencio.

**Criterios:** máximo **1 publicación/día** y **cooldown 24 h**; muestra mínima **4 sondeos y 2 casas**; evento por **Δ≥0,5 pp** en PP/PSOE/VOX/**Frente Amplio** (clave interna `SUMAR`) o **Δgap PP-PSOE≥0,5**; cambio de **bloques ≥1 escaño**; **líderes ≥0,2** o cambio de orden. Con muestra **frágil** no se publica el evento: solo la pizarra semanal, con aviso. **Blackout 24–28 nov.** Aprobación opcional con `--approval` o `29N_REQUIRE_APPROVAL=1` (queda pendiente en la cola). Detalle y cron en [`docs/CAMPANA-29N.md`](docs/CAMPANA-29N.md).

La **infografía v2** incluye voto de PP/PSOE/VOX/**Frente Amplio**/**Otros**, bloques PP+VOX vs PSOE+Frente Amplio+Podemos y un panel de **partidos territoriales** (ERC, Junts, Bildu, PNV) con su **n** y rango. No inventa voto por provincia: solo muestra los partidos territoriales que publican las casas; sus porcentajes no se suman a los bloques ni a «Otros».

## Aviso por correo

La web incluye un **aviso de doble opt-in** para saber cuándo cambia la media o
sale un sondeo nuevo. No hay cuentas ni cookies: el alta guarda email, fecha,
página, UTM, **host** del referrer (nunca la URL completa ni la IP) y la
**versión del consentimiento**. Confirmar y darse de baja exige pulsar un botón
(un `GET` no cambia el estado, para que no lo haga un escáner de correo). Los
logs de acceso se conservan 14 días y las copias de la base 30 días. La API vive
en `scripts/subs_api.py` (puerto 3031, PM2 `elecciones29n-api`, SQLite
`data/subs.db`) y el informe agregado sin PII —incluidas las versiones de
consentimiento— se obtiene con `python3 scripts/subs_report.py`.

Si el correo **ya está confirmado**, el formulario no reenvía la confirmación:
muestra «Ya estabas suscrito» y no consume el límite de email. Límites: **2 intentos/10 min por email** y **5/10 min por IP**; no reintentar en bucle.

## Salud de la muestra

La portada muestra un panel de **salud de la muestra**: número de sondeos,
encuestadoras y días desde el último. Es el principal control de calidad del
agregado.

| Estado | Criterio | Qué significa |
|---|---|---|
| **Datos suficientes** | ≥4 sondeos, ≥2 casas, último ≤4 días | media entre encuestadoras |
| **Datos frágiles** | 5–6 días o una sola casa | se publica con aviso |
| **Datos insuficientes** | <4 sondeos o ≥7 días | se publica con aviso visible |

> Al 17-nov: **15 sondeos y 11 casas en la ventana de 14 d** (6–15 nov), último **sondeo individual 15-nov** → **datos suficientes**. **Sin muestra declarada (0 %)**. Media: PP **31,22** · PSOE **26,84** · VOX **19,01** · **Frente Amplio 6,64**. Bloques: PP+VOX **50,23** · PSOE+FA+Podemos **35,14** · no asignado **14,63**.
> Se combinan encuestas individuales de Electomanía, Onda Cero, Sigma Dos, SocioMétrica, NC Report, Target Point, Sondaxe, IMOP, Celeste-Tel, GAD3 y 40dB. **ElectoPanel**, **SW Demoscopia**, **40dB tracking** y **Sigma Dos tracking** no entran en la media. **GAD3** entra con **5,0 %** de Frente Amplio, confirmado con la fuente primaria; Electomanía (7,5) y Onda Cero (6,9) quedan documentados como discrepancias. Ver [`docs/CORRECCION-29N-20261117.md`](docs/CORRECCION-29N-20261117.md).

```bash
.venv/bin/python scripts/health_report.py
```

## Corrección GAD3 y etiquetas (17-nov-2026)

- **SUMAR deja de ser una etiqueta pública de 2026.** La candidatura es **Frente Amplio**; **Sumar (2023)** queda como referencia histórica.
- **GAD3: 5,0 %** confirmado con la fuente primaria (GAD3/Datawrapper). El artículo indica 6 escaños y el gráfico 5; se documenta la discrepancia de escaños y se usa el 5,0 % de voto.
- **Agregado reabierto**: 15 sondeos, 11 casas, GAD3 incluida; PP+VOX 50,2 %, PSOE+FA+Podemos 35,1 %, no asignado 14,6 %.
- **Captura documental**: `data/sources/gad3-abc-20261109/` con HTML, CSV, metadatos y SHA-256.
- **Serie histórica**: `data/series_breaks.json`; no se presenta la serie antigua de Sumar como Frente Amplio.
- Las páginas muestran **Frente Amplio**; no hay `SUMAR` como candidatura actual en portada, radar, robustez, hemiciclo, postelectoral ni claves.
- La **clave interna de datos** sigue siendo `SUMAR` por compatibilidad; no es una etiqueta electoral pública en 2026.

## Revisión P0 histórica (23-oct-2026)

- **Ventana por fecha natural**, no por hora: 14 días contando hoy (45/90 en sus ventanas). Un sondeo del día 14 ya no entra a las 23:00 y desaparece a las 08:00.
- **Frente Amplio → SUMAR (histórico)**: el ElectoPanel del 18-oct se mapeó a la clave interna `SUMAR`. Desde el 17-nov esa equivalencia **no se usa como etiqueta pública**: la serie histórica Sumar y la candidatura Frente Amplio de 2026 no se mezclan. Ver `data/series_breaks.json`.
- **Sin doble conteo territorial**: ERC, Junts, Bildu y PNV salen de la tabla principal (en Onda Cero ya van dentro de «Otros») y se publican aparte. La tabla muestra su suma: **98,83**.
- **Etiquetas y auditoría**: «Datos suficientes/frágiles/insuficientes», muestra «3/9 con muestra (12.291 encuestados)» y casas a 45/14 d. `audit_datos.py` exige 90–110 en sondeos tracking y comprueba la suma.
- Verificación actual: **143 tests**, **233 comprobaciones, 0 fallos críticos**; `n_polls=15`, **11 casas**, último **15-nov**. Versión **0.12.0**.

## Actualización automática de sondeos

Hay dos capas:

| Capa | Qué hace | Cuándo |
|---|---|---|
| **Fuentes estructuradas** | `ingest.electomania` + `ingest.ondacero` actualizan `polls_history.csv` | 06:15 y refresco 14:15/20:15 (servidor) |
| **Prensa** | `scripts/watch_sondeos.py` detecta titulares con encuesta/sondeo y los deja en `data/candidatos_sondeos.csv` | 14:00/20:00, sin publicar |

`scripts/refresh_polls.sh` **solo reconstruye y publica si cambió el histórico**. Si no hay sondeo nuevo, no toca la web.

> **Un solo publicador (28-oct-2026).** El servidor es el único que publica:
> cron `06:15` + refrescos `14:15/20:15`. Los timers locales
> `elecciones29n.timer` y `elecciones29n-refresh.timer` están **desactivados**
> para evitar builds competidores. El portátil queda para editar y probar; si
> ejecutas `run_daily.sh` a mano, asumes que publica.

Los medios que publican la tabla solo en HTML/imagen (**El Mundo/Sigma Dos, El Español/SocioMétrica, La Razón/NC Report, elDiario/Ateneo, ABC/GAD3, El País/40dB**) no se cargan solos: el watcher los pone en cola y la tabla completa se verifica antes de importar. Es deliberado: evitar porcentajes parciales que rompan la suma 90–110 %.

## Fuentes

| Dato | Fuente | Formato |
|---|---|---|
| Sondeos (automática) | [Electomania · ElectoPanel](https://electomania.es/) | WordPress REST API · autorización escrita 23-oct-2026, enlace por pieza y escaños publicados sin recalcular |
| Sondeos (automática) | [Onda Cero · Encuestas 29N](https://www.ondacero.es/elecciones/generales/encuestas/) | HTML/JSON |
| Sondeos (manual + watcher) | [CIS](https://www.cis.es/), [El Mundo/Sigma Dos](https://www.elmundo.es/espana/encuestas/), [El Español/SocioMétrica](https://www.elespanol.com/), [La Razón/NC Report](https://www.larazon.es/), [elDiario/Ateneo del Dato](https://www.eldiario.es/), [ABC/GAD3](https://www.abc.es/), [El País/40dB](https://elpais.com/) | PDF/HTML · tabla completa verificada antes de importar |
| Contraste | [Política Sin Ruido](https://politicasinruido.com/encuestas) | HTML |
| Censo | [INE · CEL](https://www.ine.es/dyngs/CEL/es/index.htm?cid=1703) | XLSX (tablas 2/3/6/9/12) |
| Participación | [JEC](https://www.juntaelectoralcentral.es/) | tablas por elección |
| Escaños | [BOE · RD 806/2026](https://www.boe.es/diario_boe/txt.php?id=BOE-A-2026-20742) | anexo |
| Normativa | [LOREG](https://www.boe.es/buscar/act.php?id=BOE-A-1985-11672) | BOE consolidado |
| Resultados provinciales | [Ministerio del Interior · Infoelectoral](https://descargas.interior.gob.es/datasets/resultados_electorales/Elecciones-Congreso.xlsx) | XLSX (CC BY 4.0) · copia con SHA-256 en `data/raw/elecciones-congreso.xlsx` |

Cada fila de sondeo guarda `pollster`, `date`, `source_url` y `sample`. Los
metadatos del censo incluyen URL y **SHA-256** de cada XLSX.

## Arquitectura

```
ingest/electomania.py ─┐
ingest/censo.py        ├─→ data/ ─→ agg/aggregate.py ─→ gen/build.py ─→ web_tmp/
ingest/participacion.py│              (media, salud)      (HTML, OG, RSS)
ingest/escanos.py      ┘                                      │
                                                              ▼
                                     scripts/validate_site.py  ←  validación
                                                              │
                                     swap atómico (web/ ← web_tmp/)
                                                              │
                                     rsync → servidor nginx (estático)
                                                              │
                                     canary en vivo + IndexNow + purge CF
```

- **Servidor canónico**: ingesta, agregado y build corren en Python; la
  publicación es estática (nginx). El **cron del servidor** (`06:15 UTC`) ejecuta
  `scripts/run_daily_server.sh` (ingesta → build en `web_tmp/` → validación →
  swap atómico → rsync → canario → IndexNow → purge). Los timers locales están
  desactivados. No hay backend.
- **Fail-safe**: si la ingesta o la validación fallan, **no se publica nada** y
  se conserva la última versión buena (`web_prev/` para revertir).
- **Robustez del dato**: panel con cinco indicadores (sondeos, casas, días desde el
  último, % con muestra declarada y dispersión IQR entre casas), sin nota agregada.
  La tabla muestra además casas e IQR por partido; el contraste por casa incluye el
  último sondeo de cada una con su método (CIS = estimación de voto) y una nota sobre
  mín–máx frente a IQR. Explicación y límites en `/metodologia.html#robustez`. El build diario genera también `og-robustez.png` (1200×630) para RRSS. La robustez separa **fuente** y **casa** (no se suman), muestra concentración efectiva, aviso si una fuente supera el 50 %, sensibilidad al quitar Onda Cero/ElectoPanel/CIS y una ficha de **método/cobertura por casa** con «no consta» cuando la fuente no lo publica.
- **Aviso de novedades**: chip en la cabecera («Nuevo sondeo · <casa> (DD/MM)»)
  que solo aparece si la ejecución ha incorporado sondeos nuevos. Se mantiene
  durante el día y desaparece al siguiente; las medias (`kind=average`) no
  cuentan. Estado en `data/novedades_state.json` (no versionado).
- **Sin terceros**: sin cookies, sin analítica externa, sin publicidad.

## Puesta en marcha

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

bash scripts/check.sh       # compila + tests + validación + auditoría
bash scripts/run_daily.sh   # ingesta + agregado + build + deploy
python3 scripts/needs.py panel --open   # pendientes y avisos
```

### Publicación

La ejecución canónica es la del **servidor**:

```bash
bash scripts/run_daily_server.sh
```

Los timers locales (`elecciones29n.timer` y `elecciones29n-refresh.timer`)
están **desactivados** desde el 28-oct-2026. No volver a activarlos sin cambiar
la política de publicación: el 28-oct el build local de 08:49 y el del servidor
de 07:15 competían y desincronizaban `status.json`, alertas y caché.

## Alta manual de sondeos

Objetivo: **≥4 sondeos y ≥2 encuestadoras**. Rutina de 10–15 min/semana en
[`docs/RUTINA-SEMANAL.md`](docs/RUTINA-SEMANAL.md).

**Método CSV (recomendado)**: edita `data/entrada_sondeos.csv` (una fila por sondeo)
y ejecuta `python scripts/import_polls.py`.

```
pollster,date,sample,source_url,values
40dB,2026-10-20,1500,https://…,PP=31.8;PSOE=27.1;VOX=18.9;SUMAR=5.4
```

**Método comando**: un sondeo completo en una línea.

```bash
.venv/bin/python scripts/add_poll.py --date 2026-10-20 --pollster "40dB" \
  --sample 1500 --source-url "https://…" \
  --values "PP=31.8;PSOE=27.1;VOX=18.9;SUMAR=5.4;Podemos=3.3;ERC=2.0;Junts=1.2;Bildu=1.3;PNV=1.1;SAF=1.8"
```

Valida partidos, rango y suma (90–110 %). `kind=average` marca promedios de
otras casas y se excluye de la media principal.

## Estructura

```
agg/            agregado, blackout y salud de la muestra
ingest/         Electomania, censo (INE), participación (JEC), escaños (BOE), resultados oficiales (Interior)
gen/            build estático, OG, plantillas Jinja
data/           histórico de sondeos y datasets normalizados (fuente de verdad)
web/            salida estática publicada
scripts/        run_daily, check, validate_site, canary, IndexNow, add_poll, health_report
docs/           método, fuentes, rutina semanal, legal y sprint del observatorio
tests/          143 pruebas (datos, build, validador, blackout, fichas provinciales)
systemd/        servicio y timer
```

## Meteorología y participación (M5 v1)

- Panel **provincia × elección** (806 observaciones, 16 elecciones) con participación provincial y AEMET OpenData.
- Modelo con **efectos fijos** de elección y provincia y errores agrupados: precipitación **−0,041 pp/mm** (IC −0,087 a 0,005; p=0,081); en **2004–2023**, −0,041 pp/mm (p=0,007).
- Correlación intra-elección −0,136. El viento sale positivo y **no se interpreta como causal**.
- Resultados y límites en `/factores.html` y `data/m5-results.json`. Método: `docs/M5-METODOLOGIA.md`.

## Contraste por casa

Además de la media por sondeo (ponderada por recencia y muestra cuando existe), la portada muestra el **contraste por casa**: la última encuesta de cada casa en 45 días, con **peso igual por casa**. Sirve para detectar si la media está dominada por una encuestadora. Incluye CIS. No es la media principal.

## Avisos locales

- **`scripts/needs.py`**: fuente de pendientes de 29N (GSC, IRDP, tarjeta social) + chequeos automáticos (cron, datos, salud, inbox); panel `~/.config/elecciones29n/needs.html`.
- El aviso diario lo manda el **centro único** `~/Desktop/atencion` (un solo aviso, 21 servicios + 29N). Detalle: [`docs/AVISOS.md`](docs/AVISOS.md).

## Auditoría de datos

- **`scripts/audit_datos.py`**: **233 comprobaciones offline, 0 fallos críticos** (más 12 online con `--online`). Recalcula medias/MA, sumas, censo, participación, escaños, M4/M5, etiquetas de UI y contrasta Onda Cero/CIS/Electomania.
- `check.sh` la ejecuta en modo offline; informe: [`docs/AUDITORIA-DATOS.md`](docs/AUDITORIA-DATOS.md).
- Límites: no verifica el trabajo de campo de las encuestas ni el indexado de buscadores.
- **Publicación:** la auditoría es ahora una puerta previa a `/var/www`; un fallo crítico bloquea el deploy y conserva la última versión buena.

## Métricas y auditoría

- **`metrics.py`** es la fuente única de las métricas derivadas (media móvil 14 d, resumen de tarjeta, periodo de serie).
- Un **delta compara la misma base** (MA vs MA, media vs media); nunca último sondeo vs primero de otra casa.
- **Tests** y **validador** recalculan la MA desde `latest.json` y comparan con la cifra renderizada.
- Incidente y reglas: [`docs/METRICAS.md`](docs/METRICAS.md).

## PWA y actualizaciones

- Instalable: `manifest.webmanifest`, iconos 192/512/maskable y service worker.
- **Network-first** para HTML y `data/*.json`; cache-first para CSS/JS/OG/iconos.
- Aviso **«Nueva versión disponible»** con **Recargar** y **×**. El × se recuerda por
  versión y pestaña; no vuelve a molestar hasta el siguiente deploy.
- Un `[hidden]` global garantiza que ningún componente oculto se muestre por CSS.

## Calidad

- **144 tests** (`unittest`) y hook **pre-push**.
- `scripts/check.sh`: compila, tests, valida el sitio local y ejecuta la auditoría de datos.
- **Validador** de publicación: gráfico con puntos, pestañas, JSON, sitemap, OG,
  RSS, censo, participación y escaños.
- **Canario en vivo** tras cada deploy: comprueba en la URL pública el gráfico,
  el JSON, la OG, el censo, la participación, el territorio y las páginas nuevas.
- **Reversión**: `web_prev/` conserva la versión anterior.

## SEO y datos abiertos

- `sitemap.xml` (88 URLs, incluidas las 52 fichas provinciales), `robots.txt`, `llms.txt` y RSS `cambios.xml`.
- OG 1200×630, `twitter:card`, canonical y JSON-LD (`WebSite`, `Dataset`,
  `FAQPage`, `Person`).
- **IndexNow** en cada build; cache-busting `?v=` en CSS/JS.
- Datos descargables en `/data/`: JSON y CSV de sondeos, censo, participación y
  escaños.

## Límites

- Una media no sustituye a la incertidumbre; el rango no es un intervalo de confianza.
- Una sola encuestadora no es una media entre casas.
- El censo describe quién puede votar, no a quién vota.
- La simulación de Congreso es mecánica (distrito único), no una proyección.
- El Senado no se simula: depende de listas provinciales y designación autonómica.
- La calculadora provincial es un escenario mecánico con votos introducidos a mano. El hemiciclo nacional se conserva como material de método, pero no se publica como titular ni como reparto real: un distrito único produce «otros: 0». El Senado no se simula.
- No se atribuyen preferencias por edad, sexo, renta o territorio.
- No se mezclan señales sociales con sondeos, censo o participación.

## SEO 12-nov-2026

- Portada y `electorado.html` con títulos de intención (sondeos/censo) y respuesta rápida del censo.
- Las **52 fichas provinciales** incluyen FAQ visible, `FAQPage` JSON-LD y enlaces a Claves, Territorio y Electorado.
- **Pendiente:** export de **Cobertura con URLs** de las 422 páginas rastreadas sin indexar; clasificar por host/plantilla antes de decidir `noindex` o consolidación. No tocar fichas que ya traen clics.

## Hoja de ruta

- **M4 v1** · Comportamiento por grupos: ✅ hecho (CIS 3582, recuerdo 2023; edad/sexo/ideología; celdas n<30 suprimidas).
- **M5 v1** · Meteorología × participación: ✅ hecho (806 obs; −0,041 pp/mm; sin causalidad).
- **29N** · Activar resultados y participación oficiales tras la jornada (fallback manual listo).
- **Provincial** · ✅ participación 1977–2023 y votos↔escaños 2023 integrados.
- **M5b** (opcional) · placebo con el día anterior, umbrales de lluvia y robustez adicional.
- **IRDP** · revisión del índice sintético (calidad, dispersión y error histórico); **no publicar** hasta contrastar.

## Licencia y cita

Código **AGPL-3.0** ([`LICENSE`](LICENSE)). Datos agregados reutilizables citando
el proyecto.

> Miguel Castillo. *Observatorio electoral 29N*. https://elecciones29n.pruebapublica.com
>
> Datos abiertos: [10.5281/zenodo.23734740](https://doi.org/10.5281/zenodo.23734740) (v2.0-agregado; concepto: [10.5281/zenodo.23695702](https://doi.org/10.5281/zenodo.23695702))

Contacto: **info.elecciones29n@pruebapublica.com**

## Documentación legal

- `docs/LEGAL-29N.md` — fuentes, blackout, privacidad, licencias y pendientes.
- `docs/ONDA-CERO-AUTORIZACION-BORRADOR.md` — correo de autorización (no enviado).
