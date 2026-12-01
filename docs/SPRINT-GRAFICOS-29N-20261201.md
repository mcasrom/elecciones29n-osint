# Sprint · gráficos disruptivos 29N

**Fecha:** 1-dic-2026  
**Estado:** planificación, sin publicación.  
**Objetivo:** explicar el 29N con gráficos que aporten lectura, no decoración.  
**Regla:** un gráfico solo se publica si el dato sostiene la afirmación. Sin microdatos no se infiere voto individual.

## 1. Lo que ya tenemos

- Resultado provisional nacional al **99,99 %**: PP 132, PSOE 116, VOX 52; PP+VOX 184; mayoría 176.
- Participación **79,52 %**; avances 14:00 **45,74 %** y 18:00 **68,15 %**; diferencias con 2023.
- Medias y sondeos: 30 sondeos, 17 casas; robustez, efecto de casa y *leave-one-house-out*.
- CIS 3584: voto directo ponderado por provincia/CCAA; **no es resultado**.
- Resultados oficiales **2023** por provincia.
- Censo 2026, población municipal, participación histórica y geojson provincial.
- **No hay** microdatos postelectorales 29N ni resultados provinciales 2026 completos.

## 2. Gráficos viables ahora

### A. Reloj de participación
- 14:00 / 18:00 / final 2026 frente a 2023.
- Problema: el avance no es comparable con el cierre de 2023; se compara con el mismo corte.
- Formato: barras agrupadas o líneas con tres puntos.
- Dato: `resultados-29n.json`.

### B. Eficiencia del voto
- Votos por escaño por partido, 2023 frente al provisional 2026.
- Revela desproporción, no intención.
- Formato: barras horizontales ordenadas.
- Límite: 2026 es provisional; no mezclar con escaños simulados.

### C. Concentración de la oferta
- Número efectivo de partidos y cuota de los dos primeros, 2023 vs 2026.
- Formato: barras o *slope chart*.
- Dato: votos y escaños; no encuestas.

### D. Robustez de la media
- Kish, HHI de fuentes/casas y efecto de casa.
- Formato: barras de sensibilidad + tabla.
- Dato: `latest.json` y `disruptiva.json`.
- Límite: no es intervalo de confianza ni pronóstico.

### E. Intención vs resultado 2023
- CIS 3584 por provincia frente a resultado oficial 2023.
- Formato: dispersión o mapa de residuales.
- Etiqueta obligatoria: **intención preelectoral**, no voto 2026.

## 3. Gráficos bloqueados

- **Mapa de swing 2023→2026 por provincia:** falta resultado provincial 2026.
- **Mapa de ganador 2026:** falta el mismo dato.
- **Participación por provincia 2026:** falta desglose provincial.
- **Edad × partido:** requiere microdatos; no se puede reconstruir con marginales.
- **Pensionistas × partido:** requiere microdatos con situación y cuantía.
- **Primer votante × partido:** no se identifica con edad; requiere encuesta.
- **Sankey de transferencia de voto:** requiere panel o microdatos; no se hará con agregados.
- **Heatmap edad × voto:** igual; solo con microdatos y n suficiente.

## 4. Fases

### P0 · datos y permisos
- [ ] Conseguir resultados provinciales 2026 (Ministerio/JEC o dato oficial).
- [ ] Confirmar si hay microdatos CIS postelectoral 29N y condiciones de uso.
- [ ] Guardar snapshot con fecha, fuente y hash.
- [ ] Tests de join por código de provincia.

### P1 · tres gráficos con datos actuales
- [ ] Reloj de participación.
- [ ] Eficiencia del voto.
- [ ] Robustez de la media.
- [ ] Criterios: fuente, año, n, aviso y versión provisional.

### P2 · territorio
- [ ] Mapa provincial 2026: ganador, participación y margen.
- [ ] Dispersión participación vs envejecimiento/renta.
- [ ] Swing 2023→2026 vs esfuerzo de vivienda.
- [ ] Etiqueta: asociación ecológica, no voto individual.

### P3 · microdatos
- [ ] Edad × voto.
- [ ] Pensiones × voto.
- [ ] Primer votante.
- [ ] Fuente informativa × voto.
- [ ] Suprimir celdas con n<30; pesos y diseño.

## 5. Diseño y publicación

- Gráfico con una sola tesis y subtítulo explicativo.
- Nunca un pie con “datos oficiales” si son provisionales.
- Mostrar n y fuente en el propio gráfico o debajo.
- Móvil: tabla alternativa y etiquetas legibles.
- OG específica por gráfico cuando se publique.
- Nada de gráficos de tarta para categorías múltiples.

## 6. Orden recomendado

1. Reloj de participación.
2. Eficiencia del voto.
3. Robustez de la media.
4. Conseguir resultados provinciales 2026.
5. Mapa/swing.
6. Microdatos, solo si aparecen.

## 7. No hacer

- No inventar cruces edad × partido a partir de marginales.
- No llamar “voto joven” a una inferencia provincial.
- No usar “predictor” o “causa” en gráficos ecológicos.
- No mezclar 2023, provisional 2026 y oficial 2026.
- No publicar Sankey ni heatmap sin microdatos.
