"""SVG charts para la página P1 del 29N. Solo datos agregados."""
from __future__ import annotations
import html, math


def _e(s) -> str:
    return html.escape(str(s))


def _path(points):
    return " ".join((("M" if i == 0 else "L") + f"{x:.1f},{y:.1f}") for i, (x, y) in enumerate(points))


def participation_svg(p1: dict) -> str:
    adv = p1.get("participacion", {}).get("2026_avances", [])
    s26 = [float(a["pct"]) for a in adv] + [float(p1.get("participacion", {}).get("2026_final") or 0)]
    s23 = [float(a["pct"]) - float(a["diff2023"]) for a in adv] + [float(p1.get("participacion", {}).get("2023_final") or 0)]
    labels = [str(a["time"]) for a in adv] + ["cierre"]
    W, H, left, right, top, bottom = 760, 300, 52, 24, 34, 48
    def X(i): return left + (W - left - right) * i / max(1, len(labels) - 1)
    def Y(v): return top + (H - top - bottom) * (1 - (v - 0) / 100)
    parts = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Participación 2023 frente a 2026 en 14:00, 18:00 y cierre">',
             '<rect width="100%" height="100%" fill="transparent"/>']
    for g in range(0, 101, 20):
        y = Y(g)
        parts.append(f'<line x1="{left}" y1="{y:.1f}" x2="{W-right}" y2="{y:.1f}" stroke="#dfe5ef" stroke-width="1"/>')
        parts.append(f'<text x="{left-8}" y="{y+4:.1f}" text-anchor="end" font-family="system-ui" font-size="10" fill="#64748b">{g}%</text>')
    for i, lab in enumerate(labels):
        parts.append(f'<text x="{X(i):.1f}" y="{H-18}" text-anchor="middle" font-family="system-ui" font-size="11" fill="#64748b">{_e(lab)}</text>')
    parts.append(f'<path d="{_path([(X(i),Y(v)) for i,v in enumerate(s23)])}" fill="none" stroke="#8ec5ff" stroke-width="2.5" stroke-linejoin="round"/>')
    parts.append(f'<path d="{_path([(X(i),Y(v)) for i,v in enumerate(s26)])}" fill="none" stroke="#be123c" stroke-width="3" stroke-linejoin="round"/>')
    for series, color, name in ((s23, "#8ec5ff", "2023"), (s26, "#be123c", "2026")):
        for i, v in enumerate(series):
            parts.append(f'<circle cx="{X(i):.1f}" cy="{Y(v):.1f}" r="5" fill="{color}" stroke="#fff" stroke-width="2"><title>{_e(name)} · {_e(labels[i])} · {v:.2f} %</title></circle>')
            parts.append(f'<text x="{X(i):.1f}" y="{Y(v)-10:.1f}" text-anchor="middle" font-family="system-ui" font-size="10" font-weight="700" fill="{color}">{v:.1f}%</text>')
    # etiquetas de diferencia
    for i, a in enumerate(adv):
        parts.append(f'<text x="{X(i)+8:.1f}" y="{Y(s26[i])+22:.1f}" font-family="system-ui" font-size="10" fill="#166534">+{a["diff2023"]:.2f} pp</text>')
    parts.append(f'<text x="{W-right}" y="{top+10}" text-anchor="end" font-family="system-ui" font-size="10" fill="#64748b">cierre 2026: provisional</text>')
    parts.append('</svg>')
    return ''.join(parts)


def efficiency_svg(p1: dict) -> str:
    rows = p1.get("eficiencia", [])[:6]
    W, H, left, right, top, row = 760, 74 + 58 * len(rows), 145, 70, 36, 58
    vals = [float(r["votes_per_seat_2026"] or 0) for r in rows] + [float(r["votes_per_seat_2023"] or 0) for r in rows]
    mx = max(vals or [1])
    def X(v): return left + (W-left-right) * v / mx
    parts = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Votos por escaño en 2023 y 2026 provisional">',
             '<rect width="100%" height="100%" fill="transparent"/>']
    for i, r in enumerate(rows):
        y = top + i * row
        v23 = float(r["votes_per_seat_2023"] or 0); v26 = float(r["votes_per_seat_2026"] or 0)
        parts.append(f'<text x="{left-12}" y="{y+22}" text-anchor="end" font-family="system-ui" font-size="12" font-weight="700" fill="#172033">{_e(r["party"])}</text>')
        parts.append(f'<line x1="{X(v23):.1f}" y1="{y+17}" x2="{X(v26):.1f}" y2="{y+17}" stroke="#cbd5e1" stroke-width="4" stroke-linecap="round"/>')
        parts.append(f'<circle cx="{X(v23):.1f}" cy="{y+17}" r="6" fill="#8ec5ff" stroke="#fff" stroke-width="2"><title>2023: {v23:,.0f} votos/escaño</title></circle>')
        parts.append(f'<circle cx="{X(v26):.1f}" cy="{y+17}" r="6" fill="#be123c" stroke="#fff" stroke-width="2"><title>2026: {v26:,.0f} votos/escaño</title></circle>')
        parts.append(f'<text x="{X(v26)+10:.1f}" y="{y+21}" font-family="system-ui" font-size="10" fill="#be123c">{v26:,.0f}</text>')
        parts.append(f'<text x="{X(v23)+10:.1f}" y="{y+34}" font-family="system-ui" font-size="10" fill="#64748b">{v23:,.0f} (2023)</text>')
    parts.append(f'<text x="{left}" y="{H-12}" font-family="system-ui" font-size="10" fill="#64748b">2023</text>')
    parts.append(f'<text x="{left+48}" y="{H-12}" font-family="system-ui" font-size="10" fill="#667" >●</text>')
    parts.append(f'<text x="{left+78}" y="{H-12}" font-family="system-ui" font-size="10" fill="#be123c">● 2026 provisional</text>')
    parts.append('</svg>')
    return ''.join(parts)


def deviations_svg(p1: dict) -> str:
    data = p1.get("desviaciones", {})
    rows = list(data.get("rows", []))
    mean = data.get("media_privadas")
    if mean:
        rows.append(mean)
    W, H, left, right, top, row = 760, 72 + 42 * len(rows), 172, 58, 38, 42
    def X(v): return left + (W-left-right) * (max(-10.0, min(10.0, float(v))) + 10) / 20
    parts = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Desviación de las casas frente al resultado provisional">',
             '<rect width="100%" height="100%" fill="transparent"/>']
    for g in (-10, -5, 0, 5, 10):
        x = X(g)
        parts.append(f'<line x1="{x:.1f}" y1="{top-10}" x2="{x:.1f}" y2="{H-26}" stroke="#dfe5ef" stroke-width="{2 if g==0 else 1}"/>')
        parts.append(f'<text x="{x:.1f}" y="{H-10}" text-anchor="middle" font-family="system-ui" font-size="10" fill="#64748b">{g:+d}</text>')
    for i, r in enumerate(rows):
        y = top + i * row
        if r.get("cis"):
            parts.append(f'<rect x="10" y="{y-19}" width="{W-20}" height="34" rx="7" fill="#2b1a22"/>')
        elif r.get("house") == "Media privadas":
            parts.append(f'<line x1="12" y1="{y-14}" x2="{W-12}" y2="{y-14}" stroke="#64748b" stroke-dasharray="4 4"/>')
        label = str(r.get("house") or "")
        parts.append(f'<text x="{left-12}" y="{y+4}" text-anchor="end" font-family="system-ui" font-size="11" font-weight="700" fill="#172033">{_e(label)}</text>')
        pp = float(r.get("pp") or 0); ps = float(r.get("psoe") or 0)
        parts.append(f'<line x1="{X(pp):.1f}" y1="{y}" x2="{X(ps):.1f}" y2="{y}" stroke="#475569" stroke-width="2"/>')
        parts.append(f'<circle cx="{X(pp):.1f}" cy="{y}" r="5.5" fill="#8ec5ff" stroke="#fff" stroke-width="1.5"><title>{_e(label)} · PP {pp:+.2f} pp</title></circle>')
        parts.append(f'<circle cx="{X(ps):.1f}" cy="{y}" r="5.5" fill="#be123c" stroke="#fff" stroke-width="1.5"><title>{_e(label)} · PSOE {ps:+.2f} pp</title></circle>')
        parts.append(f'<text x="{X(pp)-9:.1f}" y="{y-9}" text-anchor="end" font-family="system-ui" font-size="9" fill="#8ec5ff">{pp:+.1f}</text>')
        parts.append(f'<text x="{X(ps)+9:.1f}" y="{y-9}" font-family="system-ui" font-size="9" fill="#be123c">{ps:+.1f}</text>')
    parts.append(f'<text x="{left}" y="22" font-family="system-ui" font-size="10" fill="#64748b">Desviación en puntos porcentuales · 0 = acierto</text>')
    parts.append('</svg>')
    return ''.join(parts)
