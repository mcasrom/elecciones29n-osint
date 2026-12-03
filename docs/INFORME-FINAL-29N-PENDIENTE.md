# Informe final 29N — preparación y bloqueos

**Estado:** preparado, no publicable. **Corte:** 3-dic-2026.

## Lo que ya se puede hacer

- Comparar **2023 oficial** con **2026 provisional** por partido nacional.
- Comparar participación 2023 con el avance provisional, marcando que no es oficial.
- Reutilizar censo, escaños, circunscripciones y resultados 2019/2023.
- Preparar la estructura del informe y los componentes visuales.

## Lo que no se puede hacer todavía

- Voto por **edad, sexo o ideología** en 2026: no hay microdatos postelectorales.
- Trasvase de voto 2023→2026: no hay panel ni microdatos enlazados.
- Resultado oficial por provincia: el escrutinio general es 4–7 dic.
- Conclusiones sobre “cambio de votantes”: el 2026 sigue siendo provisional.

## Datos disponibles

| Dato | Fuente | Estado |
|---|---|---|
| Censo 2026 | INE | Oficial |
| Escaños por provincia | BOE RD 806/2026 | Oficial |
| Resultados 2019/2023 | Ministerio del Interior | Oficial, en local |
| Participación histórica | JEC | Oficial |
| 2026 provisional | comparaVoto | Provisional, intermediario |
| CIS 3582 (oct) | CIS | Microdatos usados para M4 |
| CIS 3584 (preelectoral) | CIS | PDF/estimación; no resultado |
| CIS 3587 (nov) | CIS | Sensibilidad; no media |

## Gráficos posibles ahora

1. **2023 vs 2026 provisional por partido**: barras o pendiente, con aviso de provisional.
2. **Participación 2023 vs avance 2026**: solo si se etiqueta el corte y la fuente.
3. **Voto/seats 2023**: contexto oficial, no proyección.
4. **Comparación media preelectoral vs provisional**: ya existe, marcada como provisional.

## Gráficos bloqueados

- Voto por grupos de edad 2023 vs 2026.
- Voto por sexo.
- Trasvase entre partidos.
- Perfil del votante 2026.
- Cualquier conclusión causal sobre el cambio electoral.

## Puertas para publicar el informe final

- [ ] Acta/XLSX oficial del escrutinio general (4–7 dic).
- [ ] Snapshot con `fuente_url`, hora y SHA-256.
- [ ] Reconciliar 34,23/30,39 vs 32,53/28,87 y documentar denominador.
- [ ] Microdatos CIS postelectorales, si se publican.
- [ ] Recalcular MAE/sesgo y tablas por casa.
- [ ] Retirar la etiqueta provisional solo con acta oficial.

## Regla

Una conclusión sobre votantes exige microdatos o una encuesta representativa identificable. No se deduce del resultado agregado ni de una media de sondeos.
