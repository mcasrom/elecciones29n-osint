#!/usr/bin/env python3
"""Datos del sprint P1 de gráficos 29N. No publica ni modifica el sitio."""
from __future__ import annotations
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
R26 = ROOT / "web/data/resultados-29n.json"
R23 = ROOT / "web/data/resultados-2023.json"
D = ROOT / "web/data/disruptiva.json"
OUT = ROOT / "data/p1_graficos.json"


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def main() -> int:
    r26, r23, dis = load(R26), load(R23), load(D)
    n23 = r23["nacional"]
    # Comparación de participación: los avances 2026 ya traen diff con 2023.
    part = {
        "2023_final": n23["participacion"],
        "2026_final": r26["participacion"],
        "2026_avances": r26.get("advances", []),
        "nota": "Los avances se comparan con el mismo corte de 2023; el cierre provisional no es oficial.",
    }
    # Eficiencia: votos por escaño, no proyección.
    pairs = [("PP", "PP"), ("PSOE", "PSOE"), ("VOX", "VOX"), ("SUMAR", "FA")]
    eff = []
    for p23, p26 in pairs:
        v23 = int((n23.get("votos") or {}).get(p23, 0))
        s23 = int((n23.get("escanos") or {}).get(p23, 0))
        v26 = int((r26.get("votos") or {}).get(p26, 0))
        s26 = int((r26.get("diputados") or {}).get(p26, 0))
        label = "Frente Amplio" if p23 == "SUMAR" else p23
        eff.append({
            "party": label,
            "votes_2023": v23, "seats_2023": s23,
            "votes_per_seat_2023": round(v23 / s23, 0) if s23 else None,
            "votes_2026": v26, "seats_2026": s26,
            "votes_per_seat_2026": round(v26 / s26, 0) if s26 else None,
        })
    # Concentración de la oferta: número efectivo de partidos por voto.
    def enp(votes):
        total = sum(votes.values()) or 1
        return round(1 / sum((v / total) ** 2 for v in votes.values()), 2)
    frag = {
        "enp_2023": enp(n23.get("votos") or {}),
        "enp_2026": enp(r26.get("votos") or {}),
        "nota": "Solo partidos con votos en la fuente; 2026 es provisional.",
    }
    # Desviaciones de las casas: última estimación publicada frente al provisional.
    result = r26.get("pct") or {}
    base_pp = float(result.get("PP") or 0)
    base_psoe = float(result.get("PSOE") or 0)
    cis = load(ROOT / "data/cis_20261123.json")
    deviations = [{
        "house": f"CIS {cis.get('study')}",
        "date": cis.get("date"),
        "pp": round(float(cis.get("pp") or 0) - base_pp, 2),
        "psoe": round(float(cis.get("psoe") or 0) - base_psoe, 2),
        "cis": True,
    }]
    private = []
    for h in load(ROOT / "web/data/latest.json").get("house_latest", []):
        if h.get("pp") is None or h.get("psoe") is None:
            continue
        private.append({
            "house": h.get("pollster"),
            "date": h.get("date"),
            "pp": round(float(h["pp"]) - base_pp, 2),
            "psoe": round(float(h["psoe"]) - base_psoe, 2),
            "cis": False,
        })
    keep = {"GAD3", "Sigma Dos", "40dB", "Sociométrica", "DYM", "Target Point", "GESOP", "NC Report", "AtlasIntel"}
    deviations += [d for d in private if d["house"] in keep]
    deviations.sort(key=lambda d: (not d["cis"], abs(d["pp"]) + abs(d["psoe"])))
    private_mean = {
        "house": "Media privadas",
        "date": None,
        "pp": round(sum(d["pp"] for d in private) / len(private), 2) if private else None,
        "psoe": round(sum(d["psoe"] for d in private) / len(private), 2) if private else None,
        "cis": False,
    }
    rob = {
        "n_polls": dis.get("n_polls"),
        "n_houses": dis.get("n_houses"),
        "kish_effective_polls": dis.get("kish_effective_polls"),
        "source_hhi": dis.get("source_hhi"),
        "house_hhi": dis.get("house_hhi"),
        "top_source": dis.get("top_source"),
        "top_house": dis.get("top_house"),
        "nota": "Robustez descriptiva; no es intervalo de confianza.",
    }
    out = {
        "meta": {
            "generated": "2026-12-01",
            "status": "interno; no publicado",
            "sources": {
                "2026": "comparaVoto / Ministerio del Interior (provisional 99,99 %)",
                "2023": "Ministerio del Interior, resultados oficiales",
                "robustez": "latest.json / disruptiva.json",
            },
        },
        "participacion": part,
        "eficiencia": eff,
        "fragmentacion": frag,
        "robustez": rob,
        "desviaciones": {
            "resultado": {"pp": base_pp, "psoe": base_psoe},
            "rows": deviations,
            "media_privadas": private_mean,
            "nota": "Desviación = estimación publicada − resultado provisional. No es nota de calidad ni ranking. VOX no se incluye por casa: las privadas no publican ese dato en house_latest.",
        },
        "limites": [
            "No es una proyección ni un pronóstico.",
            "2026 es provisional y no oficial.",
            "No se cruzan microdatos: no hay edad × voto.",
        ],
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
