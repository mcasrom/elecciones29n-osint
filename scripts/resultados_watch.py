#!/usr/bin/env python3
"""Sonda cada 30 min las fuentes de resultados. No ingiere ni publica datos."""
from __future__ import annotations
import json, os, subprocess, urllib.request
from datetime import datetime, timezone

SOURCES = [
    ("oficial", "https://resultados.29neleccionesgenerales.es/"),
    ("intermediario", "https://api.generales29n.com/v1/congreso-2026-11/manifest.json"),
]
OUT = "/home/deploy/elecciones29n-osint/data/resultados_source_status.json"

def probe(url: str) -> dict:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=20) as r:
            return {"ok": r.status == 200, "status": r.status, "content_type": r.headers.get("content-type")}
    except Exception as exc:
        code = getattr(exc, "code", None)
        return {"ok": False, "status": code, "error": type(exc).__name__}

rows = []
for kind, url in SOURCES:
    result = probe(url)
    result.update({"kind": kind, "url": url})
    rows.append(result)
payload = {"checked_at": datetime.now(timezone.utc).isoformat(), "sources": rows}
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(payload, fh, ensure_ascii=False, indent=2)
print(json.dumps(payload, ensure_ascii=False))
