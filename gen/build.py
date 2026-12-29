from __future__ import annotations

import glob
import csv
import hashlib
import json
import math
import os
import re
import shutil
import unicodedata
from datetime import datetime, timedelta
from pathlib import Path

import pytz
from jinja2 import Environment, FileSystemLoader, select_autoescape

from agg import blackout
from gen import circunscripciones, novedades, p1_charts
from metrics import moving_average, series_span, spark_summary


TZ = pytz.timezone("Europe/Madrid")
ROOT = Path(__file__).resolve().parent.parent
OUT = "web"
SITE_URL = "https://elecciones29n.pruebapublica.com"
SITE_NAME = "elecciones29n-osint"
SITE_TITLE = "Sondeos elecciones generales 29N 2026"
SITE_DESC = (
    "Media agregada de los sondeos publicados para las elecciones generales "
    "del 29 de noviembre de 2026, con rango mínimo–máximo y datos abiertos."
)

INDEXNOW_KEY = "e29n0sint2026b7f3c1a9d4e6"
PRE_SNAPSHOT_FINAL = ROOT / "data" / "pre_election_snapshot.json"
PRE_SNAPSHOT_WORKING = ROOT / "data" / "pre_election_snapshot_working.json"
PRE_SNAPSHOT_MARKER = ROOT / "data" / "pre_election_snapshot.freeze.json"
PRE_DATA_CUTOFF = TZ.localize(datetime(2026, 11, 23, 23, 50))
PRE_DATA_CUTOFF_LABEL = "2026-11-23T23:59:59+01:00"
CIS_3584 = ROOT / "data" / "cis_3584_2026.json"
CIS_23N = ROOT / "data" / "cis_20261123.json"
PARTY_DISPLAY_PATH = ROOT / "data" / "partidos_display.json"
CORRECTION_PATH = ROOT / "data" / "correccion_20261117.json"


def _correction() -> dict:
    try:
        return json.loads(CORRECTION_PATH.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _fa_aggregate_visible() -> bool:
    return bool((_correction().get("aggregate_visible") or {}).get("SUMAR", False))

BLACKOUT_SITEMAP = [
    ("", 1.0),
    ("radar.html", 0.8),
    ("metodologia.html", 0.8),
    ("fuentes.html", 0.7),
    ("caveat.html", 0.5),
    ("glosario.html", 0.6),
    ("electorado.html", 0.7),
    ("participacion.html", 0.7),
    ("territorio.html", 0.7),
    ("circunscripciones.html", 0.6),
    ("mi-circunscripcion.html", 0.7),
    ("noche-electoral.html", 0.7),
    ("factores.html", 0.6),
    ("como-leer.html", 0.8),
    ("apoyo.html", 0.5),
    ("sobre-mi.html", 0.5),
    ("about.html", 0.5),
    ("privacidad.html", 0.2),
]

PAGES = [
    ("claves.html", "claves.html", "2026-11-11", "weekly", "0.9"),
    ("index.html", "", "2026-10-17", "daily", "1.0"),
    ("radar.html", "radar.html", "2026-11-16", "daily", "0.8"),
    ("graficos.html", "graficos.html", "2026-12-01", "weekly", "0.8"),
    ("hemiciclo.html", "hemiciclo.html", "2026-10-23", "daily", "0.8"),
    ("metodologia.html", "metodologia.html", "2026-10-17", "monthly", "0.8"),
    ("fuentes.html", "fuentes.html", "2026-10-17", "weekly", "0.7"),
    ("about.html", "about.html", "2026-10-17", "monthly", "0.5"),
    ("caveat.html", "caveat.html", "2026-10-17", "monthly", "0.5"),
    ("electorado.html", "electorado.html", "2026-10-18", "monthly", "0.7"),
    ("lideres.html", "lideres.html", "2026-11-02", "monthly", "0.6"),
    ("candidatos.html", "candidatos.html", "2026-11-05", "daily", "0.6"),
    ("dirigentes.html", "dirigentes.html", "2026-11-05", "daily", "0.6"),
    ("participacion.html", "participacion.html", "2026-10-18", "monthly", "0.7"),
    ("territorio.html", "territorio.html", "2026-10-18", "monthly", "0.7"),
    ("circunscripciones.html", "circunscripciones.html", "2026-10-22", "monthly", "0.6"),
    ("mi-circunscripcion.html", "mi-circunscripcion.html", "2026-11-04", "monthly", "0.7"),
    ("noche-electoral.html", "noche-electoral.html", "2026-10-18", "weekly", "0.7"),
    ("factores.html", "factores.html", "2026-10-18", "monthly", "0.6"),
    ("comportamiento.html", "comportamiento.html", "2026-11-18", "monthly", "0.6"),
    ("contexto-cis-3586.html", "contexto-cis-3586.html", "2026-12-07", "yearly", "0.5"),
    ("como-leer.html", "como-leer.html", "2026-10-22", "monthly", "0.8"),
    ("robustez.html", "robustez.html", "2026-10-22", "daily", "0.8"),
    ("privacidad.html", "privacidad.html", "2026-10-23", "yearly", "0.2"),
    ("glosario.html", "glosario.html", "2026-10-22", "monthly", "0.6"),
    ("novedades.html", "novedades.html", "2026-10-22", "monthly", "0.4"),
    ("apoyo.html", "apoyo.html", "2026-10-18", "yearly", "0.5"),
    ("sobre-mi.html", "sobre-mi.html", "2026-10-18", "yearly", "0.5"),
    ("en.html", "en.html", "2026-10-25", "weekly", "0.6"),
    ("en/method.html", "en/method.html", "2026-10-25", "monthly", "0.6"),
    ("en/hemicycle.html", "en/hemicycle.html", "2026-10-25", "weekly", "0.6"),
    ("en/robustness.html", "en/robustness.html", "2026-10-25", "weekly", "0.6"),
    ("en/limits.html", "en/limits.html", "2026-10-25", "monthly", "0.5"),
    ("en/data.html", "en/data.html", "2026-10-25", "weekly", "0.6"),
    ("en/competitive.html", "en/competitive.html", "2026-10-25", "weekly", "0.6"),
    ("en/majorities.html", "en/majorities.html", "2026-10-25", "weekly", "0.6"),
    ("en/post-election.html", "en/post-election.html", "2026-10-25", "weekly", "0.6"),
    ("competitivas.html", "competitivas.html", "2026-10-25", "weekly", "0.7"),
    ("gobernabilidad.html", "gobernabilidad.html", "2026-11-05", "monthly", "0.7"),
    ("escenarios.html", "escenarios.html", "2026-11-05", "monthly", "0.7"),
    ("mayorias.html", "mayorias.html", "2026-10-25", "weekly", "0.7"),
    ("postelectoral.html", "postelectoral.html", "2026-10-25", "weekly", "0.7"),
    ("incrustar.html", "incrustar.html", "2026-10-25", "monthly", "0.4"),
    ("aviso.html", "aviso.html", "2026-10-25", "monthly", "0.7"),
    ("prensa.html", "prensa.html", "2026-10-25", "monthly", "0.6"),
]


def ensure_dirs() -> None:
    os.makedirs(os.path.join(OUT, "css"), exist_ok=True)
    os.makedirs(os.path.join(OUT, "circunscripcion"), exist_ok=True)
    os.makedirs(os.path.join(OUT, "js"), exist_ok=True)
    os.makedirs(os.path.join(OUT, "data"), exist_ok=True)
    os.makedirs(os.path.join(OUT, "en"), exist_ok=True)
    os.makedirs(os.path.join(OUT, "embed"), exist_ok=True)
    os.makedirs(os.path.join(OUT, "og"), exist_ok=True)


def write_css() -> None:
    css = """/* elecciones29n-osint */
:root{--bg:#0b0c1c;--panel:#12142a;--panel2:#171a34;--fg:#eef0f6;--muted:#a7abc4;--faint:#7c819c;--accent:#ff5a1f;--accent2:#3ddc97;--blue:#8ec5ff;--line:#262a4a;--hero-a:#1b1f45;--hero-b:#0b0c1c;--btn-fg:#14080a;--badge-fg:#0b0c1c;--seat-a:#ff5a1f;--seat-b:#ff9b6b;--dot-grid:#2a2b45}
:root[data-theme="light"]{--bg:#f4f6fb;--panel:#ffffff;--panel2:#eef1f8;--fg:#131a28;--muted:#4d5a73;--faint:#75829a;--blue:#1b62c9;--line:#d9e0ee;--hero-a:#e7ecf7;--hero-b:#f4f6fb;--btn-fg:#fff;--badge-fg:#06210f;--dot-grid:#c9d3e6}
html,body{transition:background-color .25s ease,color .25s ease}
*{box-sizing:border-box}
[hidden]{display:none!important}
html{scroll-behavior:smooth}
body{margin:0;font-family:Inter,system-ui,-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif;background:radial-gradient(1200px 600px at 80% -10%,var(--hero-a) 0%,var(--hero-b) 55%);background-color:var(--bg);color:var(--fg);line-height:1.6}
a{color:var(--blue)}
.container{max-width:1120px;margin:0 auto;padding:0 20px}

/* masthead */
.masthead{border-bottom:1px solid var(--line);background:linear-gradient(180deg,rgba(23,26,52,.9),rgba(11,12,28,.6));backdrop-filter:blur(6px);position:relative}
.topbar{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:14px 0;flex-wrap:wrap}
.brand{display:flex;align-items:center;gap:10px}
.mark{width:14px;height:14px;border-radius:4px;background:linear-gradient(135deg,var(--accent),#ffb37a);box-shadow:0 0 18px rgba(255,90,31,.55)}
.brandname{font-weight:800;font-size:19px;letter-spacing:-.02em}
.brandname a{color:var(--fg);text-decoration:none}
.badge{font-size:10.5px;letter-spacing:.12em;font-weight:700;color:var(--badge-fg);background:var(--accent2);padding:3px 7px;border-radius:5px}
.themebtn{appearance:none;display:inline-flex;align-items:center;gap:7px;height:34px;padding:0 12px;border:1px solid var(--line);border-radius:999px;background:var(--panel);color:var(--fg);font:inherit;font-size:12.5px;font-weight:650;cursor:pointer;transition:border-color .15s,background .15s}
.themebtn:hover{border-color:var(--muted);background:var(--panel2)}
.themebtn:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.themebtn .ticon{font-size:14px;line-height:1}
.themebtn .tlabel{line-height:1;letter-spacing:.01em}
.status{font-size:12.5px;color:var(--muted);display:flex;align-items:center;gap:8px;font-family:ui-monospace,SFMono-Regular,Menlo,monospace}
.dot{width:8px;height:8px;border-radius:50%;background:var(--accent2);box-shadow:0 0 10px var(--accent2);animation:pulse 1.8s infinite}
.dot.off{background:var(--accent);box-shadow:0 0 10px var(--accent)}
.novedad{display:inline-flex;align-items:center;gap:6px;margin-left:10px;padding:3px 10px;border:1px solid var(--accent2);border-radius:999px;background:color-mix(in oklab,var(--accent2) 12%,transparent);color:var(--fg);font-size:12px;font-weight:600;text-decoration:none;white-space:nowrap;animation:novedadIn .5s ease-out}
.novedad:hover{border-color:var(--accent);text-decoration:none}
.novedad .ndot{width:6px;height:6px;border-radius:50%;background:var(--accent2)}
@keyframes novedadIn{from{opacity:0;transform:translateY(-4px)}to{opacity:1;transform:none}}
@media (prefers-reduced-motion: reduce){.novedad{animation:none}}
@keyframes pulse{0%,100%{opacity:1}50%{opacity:.45}}

.hero{padding:26px 0 8px}
.eyebrow{margin:0 0 8px;font-size:12px;letter-spacing:.16em;text-transform:uppercase;color:var(--accent2);font-weight:700}
.hero h1{margin:0;font-size:clamp(30px,5vw,52px);line-height:1.05;letter-spacing:-.035em;font-weight:850;max-width:16ch}
.sub{margin:12px 0 0;color:var(--muted);font-size:clamp(15px,2vw,18px);max-width:62ch}
.viewswitch{display:flex;gap:6px;flex-wrap:wrap;margin:16px 0 0}
.viewbtn{appearance:none;border:1px solid var(--line);background:var(--panel);color:var(--muted);font:inherit;font-size:13px;font-weight:600;padding:8px 13px;border-radius:999px;cursor:pointer}
.viewbtn:hover{color:var(--fg);border-color:var(--muted)}
.viewbtn.active{background:var(--accent);border-color:var(--accent);color:var(--btn-fg);font-weight:700}
.quickview{display:none}
.quickview .quickhead{margin:8px 0 4px}
.quickview .quickhead h2{font-size:clamp(22px,4vw,32px);margin:0}
body.vista-rapida .quickview{display:block}
body.vista-rapida .hero-kpis,body.vista-rapida .hero > .cta,body.vista-rapida .hero > .stamp,body.vista-rapida .tabs,body.vista-rapida .subnav{display:none}
body.vista-rapida main.container > :not(.quickview){display:none}
.hero-kpis{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin:22px 0 0}
.hk{background:linear-gradient(180deg,var(--panel2),var(--panel));border:1px solid var(--line);border-radius:14px;padding:14px 16px}
.hk b{display:block;font-size:clamp(26px,4vw,38px);line-height:1;letter-spacing:-.03em;font-weight:850}
.hk span{display:block;margin-top:6px;font-size:12px;color:var(--muted)}
.hk.accent b{color:var(--accent)}
.stamp{margin:16px 0 0;font-size:13px;color:var(--faint)}
.stamp strong{color:var(--muted)}

/* tabs */
.tabs{display:flex;gap:6px;flex-wrap:wrap;padding:14px 0 0;border-top:1px solid var(--line);margin-top:20px}
.tab{appearance:none;border:1px solid transparent;background:transparent;color:var(--muted);font:inherit;font-size:15.5px;padding:10px 16px;border-radius:9px;cursor:pointer;text-decoration:none}
.tab:hover{color:var(--fg);background:var(--panel)}
.tab.active{color:var(--bg);background:var(--fg);font-weight:700}
/* nav de páginas */
.mainnav{margin-top:14px;display:flex;flex-direction:column;gap:8px}
.navrow{display:flex;flex-wrap:wrap;align-items:center;gap:8px}
.navrow-primary{gap:6px}
.navpill{padding:8px 15px;border-radius:999px;border:1px solid var(--line);background:var(--panel);color:var(--muted);text-decoration:none;font-size:15.5px;font-weight:600}
.navpill:hover{color:var(--fg);border-color:var(--muted)}
.navpill.active{background:var(--fg);color:var(--bg);border-color:var(--fg)}
.navrow-secondary{gap:16px;font-size:14.5px;border-top:1px solid var(--line);padding-top:9px}
.navrow-secondary a{color:var(--faint);text-decoration:none}
.navrow-secondary a:hover{color:var(--fg)}
.navrow-secondary a.active{color:var(--accent);font-weight:700}
.navdata{border:1px solid var(--line);border-radius:999px;padding:6px 13px;font-size:14px;color:var(--muted)!important}
.navdata:hover{border-color:var(--accent);color:var(--accent)!important}
@media(max-width:760px){
  .navrow-primary{flex-wrap:nowrap;overflow-x:auto;-webkit-overflow-scrolling:touch;padding-bottom:4px}
  .navpill{white-space:nowrap}
  .navrow-secondary{font-size:13.5px;gap:11px}
  .status{width:100%;flex-wrap:wrap;min-width:0}
  .helpintro{flex:1 0 100%;margin:10px 0 0}
}
.subnav{display:flex;gap:16px;flex-wrap:wrap;padding:10px 0 0;font-size:14.5px}
.subnav a{color:var(--faint);text-decoration:none}
.subnav a:hover{color:var(--fg)}
.tabpanel{display:none}
.tabpanel.active{display:block}

/* content */
main{padding-bottom:10px}
h2{font-size:19px;margin:0;letter-spacing:-.01em}
h3{font-size:15px;margin:16px 0 6px}
.card{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:18px;margin:16px 0}
.cardhead{display:flex;align-items:baseline;justify-content:space-between;gap:10px;flex-wrap:wrap;margin-bottom:12px}
.tracking-card{border-left:4px solid #f2c94c;background:linear-gradient(90deg,#f2c94c10 0,var(--panel) 34%)}
.tracking-card .cardhead{border-bottom:1px solid var(--line);padding-bottom:7px}
.track-dot{display:inline-block;width:9px;height:9px;border-radius:50%;background:#f2c94c;margin-right:8px;box-shadow:0 0 0 3px #f2c94c26;vertical-align:1px;animation:trackpulse 2.6s ease-in-out infinite}
@keyframes trackpulse{0%,100%{box-shadow:0 0 0 3px #f2c94c26}50%{box-shadow:0 0 0 5px #f2c94c18}}
@media(prefers-reduced-motion:reduce){.track-dot{animation:none}}
.hint{font-size:12px;color:var(--faint)}
.muted{color:var(--muted)}
.small{font-size:13px}
.alert{border:1px solid var(--line);border-left:3px solid var(--accent);background:var(--panel2);border-radius:10px;padding:12px 14px;margin:16px 0;color:var(--muted);font-size:14px}
.alert.warn{border-left-color:#f2c94c}
.alert strong{color:var(--fg)}

/* kpis */
.kpis{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin:16px 0}
.kpi{background:linear-gradient(180deg,var(--panel2),var(--panel));border:1px solid var(--line);border-radius:14px;padding:14px 16px}
.kpi-name{display:block;font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:var(--muted);font-weight:700}
.kpi b{display:block;font-size:32px;line-height:1.1;letter-spacing:-.03em;margin-top:4px}
.kpi-range{display:block;font-size:12px;color:var(--faint);margin-top:2px}

/* table */
.tablewrap{overflow-x:auto;-webkit-overflow-scrolling:touch}
table{width:100%;border-collapse:collapse;min-width:520px}
th,td{border-bottom:1px solid var(--line);padding:9px 8px;text-align:left}
th{font-size:12px;letter-spacing:.06em;text-transform:uppercase;color:var(--faint);font-weight:700}
td.num{font-variant-numeric:tabular-nums;text-align:right}
tbody tr:hover td{background:var(--panel2)}

/* chart */
svg.chart{width:100%;height:auto;display:block}
@media(max-width:760px){svg.chart{min-width:560px}}
.chartwrap{overflow-x:auto}

/* calendario */
.cal{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;margin-top:6px}
.calev{position:relative;background:var(--panel2);border:1px solid var(--line);border-radius:10px;padding:10px 12px 10px 14px}
.calev:before{content:"";position:absolute;left:0;top:10px;bottom:10px;width:3px;border-radius:2px;background:var(--line)}
.calev b{display:block;font-size:13px}
.calev span{display:block;font-size:11.5px;color:var(--muted)}
.calev.done:before{background:var(--accent2)}
.calev.context{border-style:dashed;background:transparent}
.calev.context:before{background:var(--faint)}
.calev.active{border-color:var(--accent)}
.calev.active:before{background:var(--accent)}
.calev.active b{color:var(--accent)}
@media(max-width:760px){.cal{grid-template-columns:repeat(2,minmax(0,1fr))}}

/* legend */
.legend{display:flex;flex-wrap:wrap;gap:14px;margin:10px 2px 0;font-size:12.5px;color:var(--muted)}
.lg{display:inline-flex;align-items:center;gap:6px}
.lg i{width:10px;height:10px;border-radius:3px;display:inline-block}

/* sparks (evolución) */
.sparks{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;margin-top:6px}
.spark{background:var(--panel2);border:1px solid var(--line);border-radius:12px;padding:12px}
.sparkhead{display:flex;align-items:baseline;justify-content:space-between;gap:8px}
.sparkhead span{font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:var(--muted);font-weight:700}
.sparkhead b{font-size:20px;letter-spacing:-.02em}
.spark svg{width:100%;height:auto;display:block;margin:6px 0 2px}
.sparkfoot{display:flex;align-items:center;justify-content:space-between;font-size:11px;color:var(--faint);font-variant-numeric:tabular-nums}
.delta.up{color:var(--accent2)}
.delta.down{color:var(--accent)}
.delta.flat{color:var(--faint)}
@media(max-width:900px){.sparks{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(max-width:560px){.sparks{grid-template-columns:1fr}}

/* seats + blocks */
.seats{display:flex;flex-direction:column;gap:8px;margin-top:6px}
.seatrow{display:grid;grid-template-columns:92px 1fr 46px;align-items:center;gap:10px}
.sname{font-weight:700;font-size:14px}
.sbar{height:12px;background:var(--panel2);border-radius:6px;overflow:hidden;border:1px solid var(--line)}
.sbar i{display:block;height:100%;background:linear-gradient(90deg,var(--seat-a),var(--seat-b))}
.snum{text-align:right;font-variant-numeric:tabular-nums;font-weight:700}
.blocks{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:6px}
.block{background:var(--panel2);border:1px solid var(--line);border-radius:12px;padding:12px 14px}
.block span{display:block;font-size:12px;color:var(--muted)}
.block b{display:block;font-size:26px;letter-spacing:-.02em}
.block small{display:block;margin-top:2px;color:var(--muted);font-size:12px}
.block.win{border-color:var(--accent);box-shadow:inset 0 0 0 1px var(--accent)}
.hemi-stage{margin-top:6px}
.hemi-head{display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap;margin:2px 0 4px}
.hemi-wrap{max-width:780px;margin:0 auto 4px;padding:4px 0}
.hemi{display:block;width:100%;height:auto;overflow:visible}
.hemi-seat{transition:opacity .12s ease}
.hemi-seat:hover{stroke:var(--fg);stroke-width:1}
.hemi-legend{display:flex;flex-wrap:wrap;gap:8px 16px;align-items:center;justify-content:center;color:var(--muted);font-size:12px;margin:2px 0 10px}
.hemi-legend i{display:inline-block;width:8px;height:8px;border-radius:50%;background:var(--muted);margin-right:5px}
.hemi-blocks{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}
.dot{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:5px;vertical-align:middle}
.smallbtn{padding:5px 10px;min-width:34px;line-height:1}
#hemi-date{accent-color:var(--accent);flex:1;max-width:360px}
#hemi-label{font-variant-numeric:tabular-nums;color:var(--fg);font-size:13px;min-width:110px}

/* share + cta */
.cta{display:flex;gap:10px;flex-wrap:wrap;align-items:center;margin-top:12px}
.btn{display:inline-block;padding:9px 14px;border-radius:9px;background:var(--accent);color:var(--btn-fg);text-decoration:none;font-weight:700;font-size:14px}
.btn.ghost{background:transparent;border:1px solid var(--line);color:var(--fg);font-weight:500}
.share{display:flex;gap:8px;flex-wrap:wrap;margin-top:10px}
.share a{font-size:13px;padding:6px 11px;border:1px solid var(--line);border-radius:9px;text-decoration:none;color:var(--muted)}
.share a:hover{color:var(--fg);border-color:var(--muted)}

/* stale warning */
.stale{position:sticky;top:0;z-index:60;background:#3a0d0d;border-bottom:2px solid var(--accent);color:#ffd9c9;padding:10px 20px;font-size:14px;animation:stalePulse 1.4s infinite}
:root[data-theme="light"] .stale{background:#ffe9e2;color:#7a1f08}
.stale strong{color:#fff}
@keyframes stalePulse{0%,100%{background:#3a0d0d}50%{background:#611a1a}}

/* controles de gráfico */
.chart-controls{display:flex;align-items:center;gap:10px;margin:0 0 10px;font-size:13px;color:var(--muted)}
.chart-controls select{background:var(--panel2);color:var(--fg);border:1px solid var(--line);border-radius:8px;padding:7px 10px;font:inherit}

/* aviso nueva versión (SW) */
.swupdate{position:fixed;left:50%;bottom:18px;transform:translateX(-50%);z-index:85;display:flex;align-items:center;gap:10px;background:var(--panel2);border:1px solid var(--accent);border-radius:12px;padding:10px 14px;box-shadow:0 10px 30px rgba(0,0,0,.35);font-size:13.5px;color:var(--muted);max-width:calc(100vw - 24px)}
.swupdate strong{color:var(--fg)}
.swupdate button{border:1px solid var(--line);background:var(--panel);color:var(--fg);border-radius:8px;padding:6px 10px;font:inherit;font-size:13px;font-weight:600;cursor:pointer}
#swupdate-btn{border-color:var(--accent);color:var(--accent)}
.swupdate #swupdate-close{border:0;background:transparent;color:var(--faint);font-size:18px;padding:0 4px}
@media(max-width:600px){.swupdate{left:12px;right:12px;transform:none;bottom:12px;font-size:12.5px}}

/* salud de la muestra */
.health{display:flex;align-items:center;gap:14px;flex-wrap:wrap}
.healthitems{display:flex;gap:18px;flex-wrap:wrap;font-size:13px;color:var(--muted)}
.healthitems b{display:block;color:var(--fg);font-size:16px;line-height:1.1}
.chip{padding:5px 11px;border-radius:999px;font-size:12px;font-weight:700;border:1px solid}
.chip.ok{color:var(--accent2);border-color:var(--accent2);background:rgba(61,220,151,.10)}
.chip.warn{color:#f2c94c;border-color:#f2c94c;background:rgba(242,201,76,.10)}
.chip2{display:inline-block;padding:2px 7px;border-radius:999px;font-size:10.5px;font-weight:700;border:1px solid var(--line);color:var(--muted);background:var(--panel2);white-space:nowrap}
.chip.bad{color:var(--accent);border-color:var(--accent);background:rgba(255,90,31,.10)}

/* barras de progreso (censo) */
.prog{display:block;height:8px;background:var(--panel2);border:1px solid var(--line);border-radius:5px;overflow:hidden}
.prog i{display:block;height:100%;background:linear-gradient(90deg,var(--blue),var(--accent2))}

/* apoyo */
.support{display:inline-flex;align-items:center;gap:7px;margin-top:6px;padding:8px 14px;border:1px solid var(--line);border-radius:999px;background:var(--panel2);color:var(--fg);text-decoration:none;font-size:13.5px;font-weight:600}
.support:hover{border-color:var(--accent);color:var(--accent)}
.footer-actions{display:flex;flex-wrap:wrap;gap:8px;margin-top:12px}
.footer-actions .support{margin-top:0}
.support.kofi,.btn.kofi{background:#ff5e5b;border-color:#ff5e5b;color:#180b0b;font-weight:700}
.support.kofi:hover,.btn.kofi:hover{background:#ff7875;border-color:#ff7875;color:#180b0b}
.support.kofi:focus-visible,.btn.kofi:focus-visible{outline:2px solid var(--fg);outline-offset:2px}

/* ayuda */
.helpopen{appearance:none;border:1px solid var(--line);background:var(--panel);color:var(--muted);border-radius:999px;padding:6px 12px;font:inherit;font-size:13px;font-weight:700;cursor:pointer}
.helpopen:hover{border-color:var(--accent);color:var(--accent)}
.helpintro{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;background:var(--panel2);border:1px solid var(--line);border-left:3px solid var(--accent);border-radius:10px;padding:12px 14px;margin:16px 0;font-size:14px;color:var(--muted)}
.helpintro-actions{display:flex;align-items:center;gap:8px}
.helpintro-off{appearance:none;border:0;background:transparent;color:var(--faint);font-size:20px;line-height:1;cursor:pointer;padding:4px 8px}
.helpintro-off:hover{color:var(--fg)}
.helpbackdrop{position:fixed;inset:0;z-index:90;background:rgba(0,0,0,.55)}
.helppanel{position:fixed;top:0;right:0;bottom:0;z-index:100;width:min(430px,94vw);background:var(--panel);border-left:1px solid var(--line);padding:22px;overflow:auto;box-shadow:-20px 0 50px rgba(0,0,0,.45)}
.helphead{display:flex;align-items:center;justify-content:space-between;gap:12px;margin-bottom:8px}
.helphead h2{font-size:19px;margin:0}
.helpclose{appearance:none;border:1px solid var(--line);background:var(--panel2);color:var(--fg);width:34px;height:34px;border-radius:9px;font-size:20px;line-height:1;cursor:pointer}
.helpsteps{margin:8px 0 16px;padding-left:18px;color:var(--muted);font-size:14.5px}
.helpsteps li{margin:10px 0}
.helpsteps strong{color:var(--fg)}
.eco{margin-top:8px}
.eco a{color:var(--faint)}
.eco a:hover{color:var(--fg)}

/* captura por correo */
.subscribe{display:grid;grid-template-columns:1.15fr .85fr;gap:22px;align-items:center;background:linear-gradient(135deg,color-mix(in oklab,var(--accent) 10%,var(--panel)),var(--panel));border:1px solid var(--line);border-radius:16px;padding:20px;margin:22px 0 10px}
.subscribe-copy .eyebrow{margin-bottom:7px;color:var(--accent)}
.subscribe h2{font-size:22px;line-height:1.25;margin:0 0 8px}
.subscribe p{margin:0;color:var(--muted);font-size:14.5px}
.subform{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
.subform input[type="email"]{flex:1 1 190px;min-width:0;background:var(--bg);color:var(--fg);border:1px solid var(--line);border-radius:9px;padding:11px 12px;font:inherit;font-size:14px}
.subform input[type="email"]:focus{outline:2px solid var(--accent);outline-offset:1px;border-color:var(--accent)}
.subform button{appearance:none;border:0;border-radius:9px;background:var(--accent);color:var(--btn-fg);padding:11px 15px;font:inherit;font-size:14px;font-weight:800;cursor:pointer}
.subform button:hover{filter:brightness(1.06)}
.subform button:disabled{opacity:.65;cursor:wait}
.submsg{flex:1 0 100%;min-height:1.2em;font-size:12.5px;color:var(--muted)}
.submsg.ok{color:var(--accent2)}
.submsg.bad{color:var(--accent)}
.sublegal{flex:1 0 100%;font-size:11.5px;color:var(--faint);margin:0!important}
.sublegal a{color:var(--faint)}
.sublegal a:hover{color:var(--fg)}
.hp{position:absolute!important;left:-9999px!important;width:1px!important;height:1px!important;overflow:hidden!important}
.sr-only{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0}
@media(max-width:760px){.subscribe{grid-template-columns:1fr;gap:14px;padding:18px}.subform button{width:100%}}

/* footer */
.footer{border-top:1px solid var(--line);padding:24px 0;color:var(--faint);font-size:13.5px;margin-top:24px}
.footer p{margin:4px 0}

@media (prefers-reduced-motion: reduce){
  .dot,.stale{animation:none}
  *{scroll-behavior:auto}
}

details{border:1px solid var(--line);border-radius:10px;padding:10px 12px;margin:8px 0;background:var(--panel2)}
summary{cursor:pointer;font-size:14px}
summary::-webkit-details-marker{display:none}


/* circunscripciones */
.circgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:10px;margin-top:10px}
.circcard{display:block;background:var(--panel2);border:1px solid var(--line);border-radius:11px;padding:12px 14px;text-decoration:none;color:var(--fg)}
.circcard:hover{border-color:var(--muted);background:var(--panel)}
.circcard strong{display:block;font-size:16px}
.circcard span{display:block;color:var(--muted);font-size:12.5px;margin-top:3px}
.circcard small{display:block;color:var(--faint);font-size:12px;margin-top:6px}
.circ-table td{vertical-align:top}
.circ-table td:first-child{min-width:220px}
.marginbox{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;margin:10px 0}
.marginitem{background:var(--panel2);border:1px solid var(--line);border-radius:10px;padding:12px}
.marginitem span{display:block;font-size:12px;color:var(--muted)}
.marginitem strong{display:block;font-size:17px;line-height:1.25;margin:3px 0}
.marginitem small{display:block;font-size:12px;color:var(--faint)}
.calcbar{display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin:10px 0}
.calclabel{display:inline-flex;align-items:center;gap:6px;font-size:13px;color:var(--muted)}
.calclabel input,.calcadd input,.calcinput{background:var(--panel2);color:var(--fg);border:1px solid var(--line);border-radius:8px;padding:7px 9px;font:inherit;font-size:13px}
.calclabel input{width:78px}
.calcadd{display:flex;gap:8px;flex-wrap:wrap;margin:8px 0}
.calcadd input{flex:1 1 240px}
.calcinput{width:110px}
.calcdelete{appearance:none;border:0;background:transparent;color:var(--faint);font:inherit;font-size:12px;cursor:pointer;text-decoration:underline}
.calcdelete:hover{color:var(--accent)}
.calcsummary{margin-top:10px;padding:10px 12px;border:1px solid var(--line);border-left:3px solid var(--accent2);border-radius:9px;background:var(--panel2);font-size:13.5px;color:var(--muted)}
.scenario{margin:12px 0;padding:12px;border:1px solid var(--line);border-radius:10px;background:var(--panel2)}
.scenario-head{display:flex;justify-content:space-between;gap:10px;flex-wrap:wrap;font-size:13px;color:var(--muted);margin-bottom:10px}
.scenario-head strong{color:var(--fg)}
.scenario-grid{display:grid;gap:8px}
.scenario-row{display:grid;grid-template-columns:minmax(150px,1.4fr) minmax(120px,2fr) 78px;gap:10px;align-items:center;font-size:13px}
.scenario-row label{overflow:hidden;text-overflow:ellipsis;white-space:nowrap;color:var(--muted)}
.scenario-row input[type=range]{width:100%;accent-color:var(--accent)}
.scenario-row output{text-align:right;font-variant-numeric:tabular-nums;color:var(--fg)}
.scenario-foot{display:flex;justify-content:space-between;gap:10px;align-items:center;flex-wrap:wrap;margin-top:10px;font-size:12.5px;color:var(--faint)}
@media(max-width:600px){.scenario-row{grid-template-columns:1fr 70px}.scenario-row label{grid-column:1/-1;white-space:normal}.scenario-row input[type=range]{grid-column:1}.scenario-row output{grid-column:2}}

.pager{display:flex;justify-content:space-between;gap:12px;margin:16px 0;font-size:14px}
.pager a{color:var(--muted);text-decoration:none;border:1px solid var(--line);border-radius:9px;padding:8px 12px}
.pager a:hover{color:var(--fg);border-color:var(--muted)}
@media(max-width:760px){.marginbox{grid-template-columns:1fr}.circ-table td:first-child{min-width:170px}}

@media(max-width:760px){
  .hero-kpis,.kpis{grid-template-columns:repeat(2,minmax(0,1fr))}
  .tab{padding:8px 11px;font-size:13px}
  .blocks{grid-template-columns:1fr}
  .hemi-blocks{grid-template-columns:1fr}
  .hemi-controls{flex-wrap:wrap}
  .hemi-controls #hemi-date{flex:1 1 120px;min-width:0}
  .hemi-controls #hemi-label{flex-basis:100%;text-align:right;min-width:0}
  .seatrow{grid-template-columns:76px 1fr 40px}
}

@media(max-width:360px){
  .hemi-controls #hemi-date{flex:1 1 100%;order:4}
  .hemi-controls #hemi-prev{order:2}
  .hemi-controls #hemi-next{order:3}
  .hemi-controls #hemi-label{order:5}
}
"""
    with open(os.path.join(OUT, "css/main.css"), "w", encoding="utf-8") as f:
        f.write(css)


def write_js() -> None:
    with open(os.path.join(OUT, "js/charts.js"), "w", encoding="utf-8") as f:
        f.write("/* charts inline; no external deps */\n")


def write_cambios() -> None:
    """RSS 2.0 con un item por sondeo nuevo (fecha + encuestadora)."""
    import csv as _csv
    from email.utils import format_datetime
    from xml.sax.saxutils import escape

    hist = "data/polls_history.csv"
    groups: dict = {}
    if os.path.exists(hist):
        with open(hist, encoding="utf-8", newline="") as f:
            for row in _csv.DictReader(f):
                if (row.get("kind") or "tracking") == "average":
                    continue
                key = (row.get("date") or "", row.get("pollster") or "Electomania")
                g = groups.setdefault(key, {"url": row.get("source_url") or "", "vals": {}})
                try:
                    g["vals"][row["party"]] = float(row["value"])
                except Exception:
                    continue

    items = []
    for (d, pollster), g in sorted(groups.items(), reverse=True)[:60]:
        top = sorted(g["vals"].items(), key=lambda kv: -kv[1])[:5]
        desc = " · ".join(f"{k} {v:.1f}%" for k, v in top)
        try:
            dt = TZ.localize(datetime.strptime(d, "%Y-%m-%d").replace(hour=8))
        except Exception:
            continue
        url = g["url"] or f"{SITE_URL}/"
        title = f"Nuevo sondeo · {pollster} · {d[8:10]}/{d[5:7]}"
        items.append(
            "  <item>"
            f"<title>{escape(title)}</title>"
            f"<link>{escape(url)}</link>"
            f"<guid isPermaLink=\"false\">{escape(d + '-' + pollster)}</guid>"
            f"<pubDate>{format_datetime(dt)}</pubDate>"
            f"<description>{escape(desc + '. Media agregada, no pronóstico.')}</description>"
            "</item>"
        )
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0"><channel>'
        f"<title>{escape(SITE_TITLE)} · cambios</title>"
        f"<link>{SITE_URL}/</link>"
        f"<description>{escape(SITE_DESC)}</description>"
        f"<language>es-ES</language>"
        + ("\n" + "\n".join(items) if items else "")
        + "\n</channel></rss>\n"
    )
    with open(os.path.join(OUT, "cambios.xml"), "w", encoding="utf-8") as f:
        f.write(xml)


def write_manifest(version: str = "0.0.0") -> None:
    data = {
        "name": "Observatorio electoral 29N",
        "short_name": "29N",
        "description": SITE_DESC,
        "start_url": "/",
        "scope": "/",
        "display": "standalone",
        "background_color": "#0b0c1c",
        "theme_color": "#ff5a1f",
        "lang": "es-ES",
        "version": version,
        "icons": [
            {"src": "/icons/icon-192.png", "sizes": "192x192", "type": "image/png"},
            {"src": "/icons/icon-512.png", "sizes": "512x512", "type": "image/png"},
            {"src": "/icons/icon-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
        ],
    }
    with open(os.path.join(OUT, "manifest.webmanifest"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def write_version_json(version: str, build_ts: str, build_date: str, commit: str) -> None:
    data = {"version": version, "build": build_ts, "date": build_date, "commit": commit}
    with open(os.path.join(OUT, "version.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def write_sw(build_ts: str) -> None:
    js = f"""const CACHE = 'e29n-{build_ts}';
const ASSETS = ['/', '/css/main.css', '/js/charts.js', '/favicon.svg', '/manifest.webmanifest'];
self.addEventListener('install', e => {{
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(ASSETS)).then(() => self.skipWaiting()));
}});
self.addEventListener('message', e => {{
  if (e.data && e.data.type === 'SKIP_WAITING') self.skipWaiting();
}});
self.addEventListener('activate', e => {{
  e.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(k => k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim()));
}});
self.addEventListener('fetch', e => {{
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin !== location.origin) return;

  // Datos y JSON: solo red. Nunca caché ni respaldo offline.
  if (url.pathname.startsWith('/data/') || url.pathname.endsWith('.json')) {{
    e.respondWith(fetch(req).catch(() => new Response('{{"error":"sin_conexion"}}', {{status: 503, headers: {{'content-type': 'application/json'}}}})));
    return;
  }}

  // Navegación: red primero, caché solo como respaldo offline.
  if (req.mode === 'navigate') {{
    e.respondWith(fetch(req).then(r => {{ const c = r.clone(); caches.open(CACHE).then(x => x.put(req, c)); return r; }})
      .catch(() => caches.match(req).then(r => r || caches.match('/'))));
    return;
  }}

  e.respondWith(caches.match(req).then(r => r || fetch(req).then(res => {{
    const c = res.clone(); caches.open(CACHE).then(x => x.put(req, c)); return res;
  }})));
}});
"""
    with open(os.path.join(OUT, "sw.js"), "w", encoding="utf-8") as f:
        f.write(js)


def _remove_if_exists(rel: str) -> None:
    path = os.path.join(OUT, rel)
    if os.path.isfile(path):
        os.remove(path)


def write_blackout_sitemap(today: str) -> None:
    rows = []
    for loc, prio in BLACKOUT_SITEMAP:
        url = f"{SITE_URL}/{loc}" if loc else f"{SITE_URL}/"
        rows.append(
            "  <url>"
            f"<loc>{url}</loc>"
            f"<lastmod>{today}</lastmod>"
            "<changefreq>daily</changefreq>"
            f"<priority>{prio}</priority>"
            "</url>"
        )
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        + "".join(rows)
        + "</urlset>"
    )
    with open(os.path.join(OUT, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write(xml)


def write_blackout_cambios(now: datetime) -> None:
    stamp = now.strftime("%a, %d %b %Y %H:%M:%S %z")
    reason = blackout.blackout_reason()
    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <title>Observatorio 29N · cambios</title>
    <link>{SITE_URL}/</link>
    <description>Blackout electoral: del 24 al 28 de noviembre de 2026 no se publican ni difunden sondeos.</description>
    <language>es</language>
    <lastBuildDate>{stamp}</lastBuildDate>
    <item>
      <title>Blackout electoral 24–28 de noviembre</title>
      <link>{SITE_URL}/</link>
      <guid isPermaLink="false">blackout-2026-11</guid>
      <pubDate>{stamp}</pubDate>
      <description>{reason}</description>
    </item>
  </channel>
</rss>
"""
    with open(os.path.join(OUT, "cambios.xml"), "w", encoding="utf-8") as f:
        f.write(xml)


def write_blackout_llms() -> None:
    txt = f"""# {SITE_NAME}

> Blackout electoral del 24 al 28 de noviembre de 2026. Durante estos días no
> se publican, difunden ni reproducen sondeos electorales (LOREG art. 69.7).
> La media agregada, la robustez y sus JSON quedan retirados hasta el 29.

## Qué no está disponible
- Media agregada y simulación de escaños.
- {SITE_URL}/data/latest.json
- {SITE_URL}/data/robustez.json
- Los datos de robustez (`/robustez.html` muestra solo el aviso).
- El hemiciclo simulado (`/hemiciclo.html` muestra solo el aviso).

## Qué sigue disponible
- Metodología, fuentes y límites.
- Censo, participación, territorio y circunscripciones.
- Resultados oficiales de elecciones anteriores y datos abiertos que no son sondeos.

## Estado
- Inicio del blackout: 24 de noviembre de 2026.
- Fin del blackout: 28 de noviembre de 2026.
- Restablecimiento: 29 de noviembre de 2026.

## Contacto
- info.elecciones29n@pruebapublica.com
"""
    with open(os.path.join(OUT, "llms.txt"), "w", encoding="utf-8") as f:
        f.write(txt)


BLACKOUT_REMOVED_LINKS = (
    "en.html", "en/method.html", "en/hemicycle.html", "en/robustness.html",
    "en/limits.html", "en/data.html", "en/competitive.html", "en/majorities.html",
    "en/post-election.html", "embed/medias.html", "embed/robustez.html",
    "embed/hemiciclo.html", "mayorias.html", "postelectoral.html", "lideres.html",
    "comportamiento.html", "escenarios.html", "data/latest.json",
)


def _strip_blackout_links() -> None:
    """Quita enlaces a páginas retiradas del HTML que sigue publicado."""
    for path in glob.glob(os.path.join(OUT, "**", "*.html"), recursive=True):
        with open(path, encoding="utf-8") as f:
            text = f.read()
        original = text
        for rel in BLACKOUT_REMOVED_LINKS:
            target = r"(?:https?://[^\"']+)?/?" + re.escape(rel) + r"(?:\?[^\"']*)?"
            link = r"<a\b[^>]*\bhref=[\"']" + target + r"[\"'][^>]*>(.*?)</a>"
            text = re.sub(link, r"\1", text, flags=re.IGNORECASE | re.DOTALL)
            head = r"<link\b[^>]*\bhref=[\"']" + target + r"[\"'][^>]*>"
            text = re.sub(head, "", text, flags=re.IGNORECASE | re.DOTALL)
            src = r"(\bsrc=[\"'])" + target + r"([\"'])"
            text = re.sub(src, r"\1/\2", text, flags=re.IGNORECASE)
        if text != original:
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)


def write_blackout_site(
    now: datetime, build_ts: str, build_date: str, version: str, commit: str
) -> None:
    ensure_dirs()
    write_css()
    write_js()
    write_robots()
    write_indexnow_key()
    write_favicon()
    write_manifest(version)
    write_sw(build_ts)
    write_version_json(version, build_ts, build_date, commit)

    env = Environment(
        loader=FileSystemLoader("gen/templates"),
        autoescape=select_autoescape(["html", "xml"]),
    )
    tpl = env.get_template("blackout.html.j2")
    pages = [
        ("index.html", "Blackout electoral 24–28 nov 2026", "Blackout electoral", "/"),
        ("robustez.html", "Robustez del dato · blackout", "Robustez del dato retirada", "/robustez.html"),
        ("novedades.html", "Novedades · blackout", "Novedades retiradas", "/novedades.html"),
        ("hemiciclo.html", "Hemiciclo · blackout", "Hemiciclo retirado", "/hemiciclo.html"),
        ("radar.html", "Radar de sondeos · blackout", "Radar de sondeos retirado", "/radar.html"),
    ]
    for filename, title, heading, canonical in pages:
        html = tpl.render(
            site_url=SITE_URL,
            page_title=title,
            page_heading=heading,
            canonical=canonical,
        )
        with open(os.path.join(OUT, filename), "w", encoding="utf-8") as f:
            f.write(html)

    for rel in ("data/latest.json", "data/robustez.json", "data/status.json", "data/changelog.json", "data/v1/latest.json", "data/v1/robustez.json", "data/v1/status.json", "data/cis_lideres_2026.json", "data/cis-m4-2026.json", "data/cis-m4-2023.csv", "og-robustez.png", "og.png", "og-hemiciclo.png", "en.html", "en/method.html", "en/hemicycle.html", "en/robustness.html", "en/limits.html", "en/data.html", "en/competitive.html", "en/majorities.html", "en/post-election.html", "embed/medias.html", "embed/robustez.html", "embed/hemiciclo.html", "mayorias.html", "postelectoral.html", "lideres.html", "comportamiento.html", "escenarios.html", "data/escenarios.json", "data/disruptiva.json"):
        _remove_if_exists(rel)
    for path in glob.glob(os.path.join(OUT, "og*.png")):
        _remove_if_exists(os.path.relpath(path, OUT))
    for path in glob.glob(os.path.join(OUT, "og", "*.png")):
        _remove_if_exists(os.path.relpath(path, OUT))

    _strip_blackout_links()

    marker = {
        "active": True,
        "start": blackout.BLACKOUT_START.isoformat(),
        "end": blackout.BLACKOUT_END.isoformat(),
        "reason": blackout.blackout_reason(),
    }
    with open(os.path.join(OUT, "data", "blackout.json"), "w", encoding="utf-8") as f:
        json.dump(marker, f, ensure_ascii=False, indent=2)

    write_blackout_sitemap(now.strftime("%Y-%m-%d"))
    write_blackout_cambios(now)
    write_blackout_llms()


def write_robots() -> None:
    robots = (
        "User-agent: *\n"
        "Allow: /\n"
        f"\nSitemap: {SITE_URL}/sitemap.xml\n"
    )
    with open(os.path.join(OUT, "robots.txt"), "w", encoding="utf-8") as f:
        f.write(robots)


def write_sitemap(today: str, extra_pages: list | None = None) -> None:
    rows = []
    pages = list(PAGES)
    for loc in extra_pages or []:
        pages.append((loc, loc, today, "monthly", "0.5"))
    for path, loc, lastmod, freq, prio in pages:
        url = f"{SITE_URL}/{loc}" if loc else f"{SITE_URL}/"
        rows.append(
            "  <url>"
            f"<loc>{url}</loc>"
            f"<lastmod>{today}</lastmod>"
            f"<changefreq>{freq}</changefreq>"
            f"<priority>{prio}</priority>"
            "</url>"
        )
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(rows)
        + "\n</urlset>\n"
    )
    with open(os.path.join(OUT, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write(xml)


def write_indexnow_key() -> None:
    with open(os.path.join(OUT, f"{INDEXNOW_KEY}.txt"), "w", encoding="utf-8") as f:
        f.write(INDEXNOW_KEY)


def write_llms() -> None:
    txt = f"""# {SITE_NAME}

> Media agregada de sondeos publicados para las elecciones generales de España
> del 29 de noviembre de 2026. No es un pronóstico ni una estimación de
> intención de voto: es la media móvil (14 días) de los sondeos publicados,
> con el rango mínimo–máximo observado.

## Qué ofrece
- Media móvil 14d por partido, con mínimo, máximo y n de sondeos.
- Serie temporal por partido (JSON) y datos descargables.
- Fichas de las 52 circunscripciones con resultados oficiales 2019/2023,
  escaño marginal y calculadora D'Hondt.
- Simulación nacional de escaños por fecha de sondeo (D'Hondt de distrito único, 350 escaños),
  con método y límites: no es una proyección ni la composición real.
- Provincias competitivas por margen oficial 2023 (contexto, no proyección).
- OG 1200×630 por provincia para compartir cada ficha local.
- Calculadora de mayorías sobre el hemiciclo (aritmética, no pactos).
- Gobernabilidad 2023: 176 escaños, partidos territoriales y escenarios de suma, sin probabilidades.
- Calibración post-electoral (se activa tras el escrutinio).
- Sección EN (Summary, Method, Hemicycle, Robustness, Limits, Data).
- Metodología, fuentes y límites explicados.

## Datos
- {SITE_URL}/data/latest.json
- {SITE_URL}/data/robustez.json
- {SITE_URL}/data/status.json
- {SITE_URL}/data/changelog.json
- {SITE_URL}/data/v1/latest.json
- {SITE_URL}/data/v1/robustez.json
- {SITE_URL}/data/v1/status.json
- {SITE_URL}/data/v1/schema.json
- {SITE_URL}/data/congreso-oficial.json
- {SITE_URL}/circunscripciones.html
- {SITE_URL}/hemiciclo.html
- {SITE_URL}/competitivas.html
- {SITE_URL}/gobernabilidad.html
- {SITE_URL}/data/gobernabilidad.json
- {SITE_URL}/mayorias.html
- {SITE_URL}/postelectoral.html
- {SITE_URL}/contexto-cis-3586.html
- {SITE_URL}/data/cis-3586-2026.json
- {SITE_URL}/embed/medias.html
- {SITE_URL}/en.html
- {SITE_URL}/en/method.html
- {SITE_URL}/en/hemicycle.html
- {SITE_URL}/en/robustness.html
- {SITE_URL}/en/limits.html
- {SITE_URL}/en/data.html
- {SITE_URL}/en/competitive.html
- {SITE_URL}/en/majorities.html
- {SITE_URL}/en/post-election.html
- {SITE_URL}/embed/robustez.html
- {SITE_URL}/embed/hemiciclo.html
- {SITE_URL}/incrustar.html
- {SITE_URL}/aviso.html
- {SITE_URL}/prensa.html
- {SITE_URL}/novedades.html
- {SITE_URL}/cambios.xml
- {SITE_URL}/privacidad.html
- {SITE_URL}/sitemap.xml

## Límites
- Solo sondeos publicados (no hay microdatos ni cocina de encuestas).
- Prohibido publicar sondeos del 24 al 28 de noviembre (JEC/LOREG); el
  agregado y sus JSON se retiran en esas fechas, los endpoints retirados
  responden 410 y se restablecen el 29.
- Una media no sustituye a la incertidumbre: revisar siempre el rango.

## Código
- https://github.com/mcasrom/elecciones29n-osint (AGPL-3.0)

## Contacto
- info.elecciones29n@pruebapublica.com

## Cita
Miguel Castillo. {SITE_NAME}: media agregada de sondeos, elecciones
generales 29N 2026. {SITE_URL}
"""
    with open(os.path.join(OUT, "llms.txt"), "w", encoding="utf-8") as f:
        f.write(txt)


def write_favicon() -> None:
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
        '<rect width="64" height="64" rx="12" fill="#0f1026"/>'
        '<rect x="10" y="30" width="10" height="24" rx="2" fill="#ff5a1f"/>'
        '<rect x="27" y="20" width="10" height="34" rx="2" fill="#3ddc97"/>'
        '<rect x="44" y="12" width="10" height="42" rx="2" fill="#8ec5ff"/>'
        "</svg>"
    )
    with open(os.path.join(OUT, "favicon.svg"), "w", encoding="utf-8") as f:
        f.write(svg)


HEMI_PARTY_COLORS = {
    "PP": "#1d84ce",
    "PSOE": "#e30613",
    "VOX": "#63be21",
    "SUMAR": "#d6336c",
    "FA": "#d6336c",
    "ERC": "#f2a900",
    "EH Bildu": "#8dbf2e",
    "Junts": "#20c0b2",
    "JxCAT": "#20c0b2",
    "ADELANTE ANDALUCÍA": "#0fdea0",
    "Adelante Andalucía": "#0fdea0",
    "EAJ-PNV": "#008135",
    "PNV": "#008135",
    "COMPROMIS-EUPV-PODEM-ERPV": "#e85d0c",
    "Compromís-EUPV-Podem-ERPV": "#e85d0c",
    "BNG": "#76b3dd",
    "UPN-PP": "#2e5aa7",
    "UPN": "#2e5aa7",
    "CCA-1ºCAN": "#e8c400",
    "CC": "#e8c400",
    "PODEMOS": "#7c3aed",
    "Cs": "#eb6109",
    "Otros": "#8a867d",
}
HEMI_LEFT = ["PODEMOS", "SUMAR", "PSOE"]
HEMI_RIGHT = ["PP", "VOX"]

REF_CONGRESO = [
    ("PP", 137), ("PSOE", 121), ("VOX", 33), ("SUMAR", 31),
    ("ERC", 7), ("Junts", 7), ("EH Bildu", 6), ("PNV", 5),
    ("BNG", 1), ("CC", 1), ("UPN", 1),
]


def simulate_congress(parties: list, total: int = 350, threshold: float = 3.0) -> dict:
    """Simulación mecánica D'Hondt nacional. NO es una proyección."""
    cands = [(p["party"], float(p["mean"])) for p in parties if float(p["mean"]) >= threshold]
    if not cands:
        return {}
    seats = {name: 0 for name, _ in cands}
    for _ in range(total):
        best = max(cands, key=lambda c: c[1] / (seats[c[0]] + 1))
        seats[best[0]] += 1
    return dict(sorted(seats.items(), key=lambda kv: kv[1], reverse=True))


MESES_CORTOS = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]


def fmt_fecha_corta(iso: str) -> str:
    try:
        d = datetime.strptime(iso, "%Y-%m-%d")
    except Exception:
        return iso
    return f"{d.day} {MESES_CORTOS[d.month - 1]} {d.year}"


def _hemi_rows(total: int = 350, rows: int = 11) -> list[list[tuple[float, float]]]:
    """Filas de escaños del semicírculo, de la interior a la exterior."""
    radii = [55.0 + i * (160.0 - 55.0) / (rows - 1) for i in range(rows)]
    raw = [total * r / sum(radii) for r in radii]
    counts = [int(x) for x in raw]
    falta = total - sum(counts)
    orden = sorted(range(rows), key=lambda i: raw[i] - counts[i], reverse=True)
    for i in orden[:falta]:
        counts[i] += 1

    cx, cy = 180.0, 184.0
    out: list[list[tuple[float, float]]] = []
    for r, n in zip(radii, counts):
        row = []
        for i in range(n):
            ang = math.pi - (i + 0.5) * math.pi / n
            row.append((cx + r * math.cos(ang), cy - r * math.sin(ang)))
        out.append(row)
    return out


def _hemi_order(seats: dict[str, int]) -> list[str]:
    left = [p for p in HEMI_LEFT if seats.get(p)]
    right = [p for p in HEMI_RIGHT if seats.get(p)]
    center = sorted(
        [p for p, n in seats.items() if n and p not in HEMI_LEFT + HEMI_RIGHT],
        key=lambda p: (-seats[p], p),
    )
    return left + center + right


def _hemi_alloc(counts: dict[str, int], row_sizes: list[int]) -> list[dict[str, int]]:
    """Reparte cada partido entre las filas sin romper las cuñas izquierda-derecha."""
    order = _hemi_order(counts)
    remaining = dict(counts)
    out: list[dict[str, int]] = []
    for idx, n in enumerate(row_sizes):
        if idx == len(row_sizes) - 1:
            alloc = {p: remaining[p] for p in order if remaining.get(p)}
        else:
            remtot = sum(remaining.values())
            q = {p: n * remaining.get(p, 0) / remtot for p in order}
            alloc = {p: int(math.floor(q[p])) for p in order}
            left = n - sum(alloc.values())
            for p in sorted(
                order, key=lambda p: (q[p] - alloc[p], -order.index(p)), reverse=True
            )[:left]:
                alloc[p] += 1
        for p in order:
            remaining[p] -= alloc.get(p, 0)
        out.append({p: k for p, k in alloc.items() if k})
    return out


def build_hemicycle_svg(seats: list[dict]) -> str:
    """SVG de 350 escaños. No es una proyección: solo dibuja el reparto recibido."""
    counts = {r["party"]: int(r["seats"]) for r in seats if int(r.get("seats") or 0) > 0}
    total = sum(counts.values())
    if total < 350:
        counts["Otros"] = counts.get("Otros", 0) + (350 - total)
    elif total > 350:
        sobra = total - 350
        for p in sorted(counts, key=lambda x: counts[x]):
            if sobra <= 0:
                break
            quita = min(sobra, counts[p])
            counts[p] -= quita
            sobra -= quita
        counts = {p: n for p, n in counts.items() if n > 0}

    rows = _hemi_rows(350)
    alloc = _hemi_alloc(counts, [len(r) for r in rows])

    right = sum(counts.get(p, 0) for p in ("PP", "VOX"))
    left = sum(counts.get(p, 0) for p in ("PSOE", "SUMAR", "PODEMOS"))
    parts = [
        '<svg class="hemi" viewBox="0 0 360 205" role="img" '
        f'aria-label="Simulación nacional de escaños: {right} escaños PP y VOX, {left} PSOE, Frente Amplio y Podemos, '
        f'{350 - right - left} otros">'
    ]
    parts.append('<line x1="180" y1="20" x2="180" y2="184" stroke="var(--muted)" stroke-width=".8" stroke-dasharray="3 4" opacity=".85"/>')
    parts.append('<text x="180" y="14" text-anchor="middle" fill="var(--muted)" font-size="9">175 · referencia</text>')
    for row, block in zip(rows, alloc):
        sequence: list[str] = []
        for p in _hemi_order(counts):
            sequence.extend([p] * block.get(p, 0))
        for (x, y), party in zip(row, sequence):
            color = HEMI_PARTY_COLORS.get(party, HEMI_PARTY_COLORS["Otros"])
            display = "Frente Amplio" if party == "SUMAR" else party
            parts.append(
                f'<circle cx="{x:.2f}" cy="{y:.2f}" r="3.6" fill="{color}" '
                f'stroke="var(--panel)" stroke-width=".5" class="hemi-seat">'
                f'<title>{display}</title></circle>'
            )
    parts.append('<text x="18" y="202" fill="var(--muted)" font-size="10">Izquierda</text>')
    parts.append('<text x="342" y="202" fill="var(--muted)" font-size="10" text-anchor="end">Derecha</text>')
    parts.append('</svg>')
    return "".join(parts)


def build_hemicycle(entries: list) -> list:
    out = []
    for e in entries:
        seat_rows = [
            {**r, "party_label": party_label(r["party"]), "color": HEMI_PARTY_COLORS.get(r["party"], HEMI_PARTY_COLORS["Otros"])}
            for r in e.get("seats", [])
        ]
        majority = e.get("majority", "none")
        out.append({
            **e,
            "label": fmt_fecha_corta(e["date"]) + (" · hoy" if e.get("is_current") else ""),
            "window_label": fmt_fecha_corta(e["window_start"]) + " – " + fmt_fecha_corta(e["date"]),
            "svg": build_hemicycle_svg(e.get("seats", [])),
            "seat_rows": seat_rows,
            "majority_label": (
                "PP + VOX" if majority == "right"
                else "PSOE + Sumar + Podemos" if majority == "left"
                else "Sin mayoría"
            ),
        })
    return out


def fmt_miles(n) -> str:
    try:
        return f"{int(n):,}".replace(",", ".")
    except Exception:
        return str(n)


def build_age_chart(edad: list) -> str:
    if not edad:
        return ""
    W, row_h, pad_l, pad_r, pad_t = 760, 30, 104, 78, 34
    H = pad_t + row_h * len(edad) + 8
    vmax = max((e["total"] for e in edad), default=1) or 1
    scale = (W - pad_l - pad_r) / vmax
    parts = [
        f'<svg class="chart" viewBox="0 0 {W} {H}" role="img" aria-label="Electores por edad y sexo">',
        f'<rect x="{pad_l}" y="6" width="10" height="10" rx="2" fill="#8ec5ff"/>',
        f'<text x="{pad_l+16}" y="15" fill="var(--muted)" font-size="11">Mujeres</text>',
        f'<rect x="{pad_l+90}" y="6" width="10" height="10" rx="2" fill="#ff5a1f"/>',
        f'<text x="{pad_l+106}" y="15" fill="var(--muted)" font-size="11">Hombres</text>',
    ]
    for i, e in enumerate(edad):
        y = pad_t + i * row_h
        wm = e["mujeres"] * scale
        wh = e["hombres"] * scale
        parts.append(f'<text x="{pad_l-8}" y="{y+13}" text-anchor="end" fill="var(--muted)" font-size="11">{e["grupo"]}</text>')
        parts.append(f'<rect x="{pad_l}" y="{y+3}" width="{wm:.1f}" height="16" fill="#8ec5ff"/>')
        parts.append(f'<rect x="{pad_l+wm:.1f}" y="{y+3}" width="{wh:.1f}" height="16" fill="#ff5a1f"/>')
        parts.append(f'<text x="{pad_l+wm+wh+8:.1f}" y="{y+16}" fill="var(--muted)" font-size="11">{fmt_miles(e["total"])}</text>')
    parts.append("</svg>")
    return "".join(parts)


def build_cera_chart(paises: list) -> str:
    if not paises:
        return ""
    W, row_h, pad_l, pad_r, pad_t = 760, 28, 186, 76, 10
    H = pad_t + row_h * len(paises) + 6
    vmax = max((p["electores"] for p in paises), default=1) or 1
    scale = (W - pad_l - pad_r) / vmax
    parts = [f'<svg class="chart" viewBox="0 0 {W} {H}" role="img" aria-label="Residentes en el extranjero por país">']
    for i, p in enumerate(paises):
        y = pad_t + i * row_h
        w = p["electores"] * scale
        parts.append(f'<text x="{pad_l-8}" y="{y+14}" text-anchor="end" fill="var(--muted)" font-size="11">{p["pais"][:26]}</text>')
        parts.append(f'<rect x="{pad_l}" y="{y+4}" width="{w:.1f}" height="15" rx="3" fill="#3ddc97" opacity="0.85"/>')
        parts.append(f'<text x="{pad_l+w+8:.1f}" y="{y+16}" fill="var(--muted)" font-size="11">{fmt_miles(p["electores"])}</text>')
    parts.append("</svg>")
    return "".join(parts)


def fmt_pct(v) -> str:
    try:
        return f"{float(v):.2f}".replace(".", ",")
    except Exception:
        return str(v)


def build_meteo_rows(meteo: dict) -> list:
    rows = []
    for date, e in sorted(meteo.get("elecciones", {}).items()):
        provs = [p for p in e.get("provincias", {}).values() if p.get("n")]
        n = sum(p["n"] for p in provs)
        if not n:
            continue
        def w(key):
            pairs = [(p[key], p["n"]) for p in provs if p.get(key) is not None]
            if not pairs:
                return None
            return round(sum(v * nn for v, nn in pairs) / sum(nn for _, nn in pairs), 2)
        rows.append({
            "fecha": date,
            "n_estaciones": int(n),
            "prec_media": w("prec_media"),
            "lluvia_pct": w("lluvia_pct"),
            "tmax_media": w("tmax_media"),
        })
    return rows


def build_house_compare(house: dict, parties: list) -> list:
    main = {p["party"]: p["mean"] for p in parties}
    territorial = {p["party"] for p in parties if p.get("territorial")}
    rows = []
    for p in house.get("parties", []):
        if p.get("party") == "Otros" or p.get("party") in territorial:
            continue
        m = main.get(p["party"])
        rows.append({
            "party": p["party"], "party_label": party_label(p["party"]), "mean": p["mean"], "min": p["min"],
            "max": p["max"], "n_houses": p["n_houses"],
            "poll_mean": m, "diff": round(p["mean"] - m, 2) if m is not None else None,
        })
    return rows[:6]




def snapshot_due(now: datetime) -> bool:
    """La foto final se crea en la última build antes del blackout."""
    return now >= PRE_DATA_CUTOFF


def _snapshot_payload(latest: dict) -> dict:
    return {
        "updated_at": latest.get("updated_at"),
        "n_polls": latest.get("n_polls"),
        "parties": [
            {k: p.get(k) for k in ("party", "mean", "min", "max", "n")}
            for p in latest.get("parties", [])
        ],
        "house_latest": latest.get("house_latest", []),
        "hemicycle_last": (latest.get("hemicycle") or [{}])[-1],
    }


def write_pre_election_snapshot(latest: dict, now: datetime) -> bool:
    """Guarda una foto de trabajo o, tras el corte, una foto final inmutable."""
    if PRE_SNAPSHOT_MARKER.exists():
        return False
    payload = _snapshot_payload(latest)
    if not snapshot_due(now):
        with open(PRE_SNAPSHOT_WORKING, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        return False
    payload["data_cutoff_at"] = PRE_DATA_CUTOFF_LABEL
    payload["frozen_at"] = now.isoformat()
    raw = json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True)
    payload["sha256"] = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    tmp = PRE_SNAPSHOT_FINAL.with_suffix(".json.tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    os.replace(tmp, PRE_SNAPSHOT_FINAL)
    with open(PRE_SNAPSHOT_MARKER, "w", encoding="utf-8") as f:
        json.dump({
            "sha256": payload["sha256"],
            "frozen_at": payload["frozen_at"],
            "data_cutoff_at": PRE_DATA_CUTOFF_LABEL,
            "n_polls": payload["n_polls"],
        }, f, ensure_ascii=False, indent=2)
    return True


def build_calibration(resultados: dict, snapshot: dict) -> dict:
    """Comparación pre-electoral vs escrutinio oficial, si ambos existen.

    Solo comparación de voto: la simulación nacional de escaños no se usa para
    calibrar. El denominador es el de votos válidos oficiales; si falta, se
    avisa y se usa la suma de los partidos importados.
    """
    if not resultados or not snapshot:
        return {"status": "pending"}
    votes = resultados.get("votos") or {}
    validos = int(resultados.get("votos_validos") or 0)
    denominator_source = "votos válidos totales (votantes - nulos; incluye blanco y candidaturas)"
    if not validos:
        validos = sum(int(v) for v in votes.values())
        denominator_source = "suma de votos importados"
    def vote_value(name):
        for key, value in votes.items():
            if str(key).upper() == name.upper():
                return int(value)
        return None

    snap = {p.get("party"): p for p in snapshot.get("parties", [])}
    rows = []

    def comparable(party):
        official = vote_value(party)
        snap_key = party
        label = party
        if party == "FA":
            if official is None:
                official = vote_value("SUMAR")
                label = "SUMAR" if official is not None else "FA"
            if "FA" not in snap and "SUMAR" in snap:
                snap_key = "SUMAR"
        elif party == "SUMAR":
            if official is None:
                official = vote_value("FA")
                if official is not None:
                    label = "FA"
                    snap_key = "FA" if "FA" in snap else "SUMAR"
        if official is None or snap_key not in snap:
            return None
        return label, official, snap_key

    # Partidos fijados en el pre-registro 1.0. Podemos queda para el bloque.
    if validos:
        for party in ("PP", "PSOE", "VOX", "FA", "ERC", "JUNTS", "PNV"):
            item = comparable(party)
            if not item:
                continue
            label, value, snap_key = item
            poll = float(snap[snap_key].get("mean") or 0)
            official = 100.0 * value / validos
            rows.append({
                "party": label,
                "poll": round(poll, 2),
                "official": round(official, 2),
                "error": round(poll - official, 2),
            })
    mae = round(sum(abs(r["error"]) for r in rows) / len(rows), 2) if rows else None
    bias = round(sum(r["error"] for r in rows) / len(rows), 2) if rows else None

    block_rows = []
    if validos:
        for label, parties in (("PP + VOX", ("PP", "VOX")), ("PSOE + SUMAR + PODEMOS", ("PSOE", "SUMAR", "PODEMOS"))):
            values = [vote_value(party) for party in parties]
            if any(value is None for value in values) or any(party not in snap for party in parties):
                continue
            poll = sum(float(snap[party].get("mean") or 0) for party in parties)
            official = 100.0 * sum(values) / validos
            block_rows.append({
                "bloc": label,
                "poll": round(poll, 2),
                "official": round(official, 2),
                "error": round(poll - official, 2),
            })

    house_rows = []
    if validos:
        for h in snapshot.get("house_latest", []):
            pollster = h.get("pollster") or "?"
            date = h.get("date") or ""
            for party, key in (("PP", "pp"), ("PSOE", "psoe")):
                if party not in votes or h.get(key) is None:
                    continue
                poll = float(h[key])
                official = 100.0 * int(votes[party]) / validos
                house_rows.append({
                    "pollster": pollster,
                    "date": date,
                    "party": party,
                    "poll": round(poll, 2),
                    "official": round(official, 2),
                    "error": round(poll - official, 2),
                })
    house_mae = round(sum(abs(r["error"]) for r in house_rows) / len(house_rows), 2) if house_rows else None

    return {
        "status": "ready" if (rows or house_rows) else "pending",
        "provisional": ((resultados.get("meta") or {}).get("tipo") or "provisional") != "oficial",
        "rows": rows,
        "mae": mae,
        "bias": bias,
        "house_rows": house_rows,
        "house_mae": house_mae,
        "block_rows": block_rows,
        "n": len(rows),
        "house_n": len(house_rows),
        "votos_validos": validos,
        "denominator_source": denominator_source,
        "snapshot_updated": snapshot.get("updated_at"),
        "snapshot_n_polls": snapshot.get("n_polls"),
        "official_url": (resultados.get("meta") or {}).get("url"),
        "official_updated": (resultados.get("meta") or {}).get("actualizado"),
    }

def build_competitive_provinces(congreso: dict, oficial: dict, circ_pages: list) -> tuple:
    """Provincias ordenadas por margen oficial 2023 entre los dos primeros.

    Es contexto factual, no una proyección: usa el resultado oficial de 2023.
    """
    punto = (congreso.get("elecciones") or {}).get("2023-07-23") or {}
    provincias = punto.get("provincias") or []
    off = {p.get("nombre"): p for p in ((oficial.get("elecciones") or {}).get("2023-07-23") or {}).get("provincias", [])}
    slug = {p.get("nombre"): p.get("slug") for p in circ_pages}
    rows = []
    for p in provincias:
        nombre = p.get("nombre")
        votos = p.get("votos") or {}
        escanos = p.get("escanos") or {}
        if not votos:
            continue
        top = sorted(votos.items(), key=lambda kv: (-kv[1], kv[0]))
        if len(top) < 2:
            continue
        (p1, v1), (p2, v2) = top[0], top[1]
        validos = (off.get(nombre) or {}).get("validos") or sum(votos.values()) or 1
        rows.append({
            "nombre": nombre,
            "slug": slug.get(nombre),
            "escanos": sum(escanos.values()),
            "winner": p1,
            "second": p2,
            "winner_votes": v1,
            "second_votes": v2,
            "winner_seats": int(escanos.get(p1, 0)),
            "second_seats": int(escanos.get(p2, 0)),
            "margin": round(100.0 * (v1 - v2) / validos, 2),
            "seat_gap": abs(int(escanos.get(p1, 0)) - int(escanos.get(p2, 0))),
            "turnout": p.get("participacion"),
        })
    rows.sort(key=lambda r: (r["margin"], r["nombre"] or ""))
    summary = {
        "n": len(rows),
        "lt5": sum(1 for r in rows if r["margin"] < 5),
        "lt10": sum(1 for r in rows if r["margin"] < 10),
    }
    return rows, summary

def build_escenarios_charts(e):
    if not e:
        return {}
    labels = {"PP": "PP", "PSOE": "PSOE", "VOX": "VOX", "SUMAR": "Sumar", "ERC": "ERC", "EH Bildu": "EH Bildu", "PNV": "PNV", "JUNTS": "Junts", "BNG": "BNG", "UPN": "UPN", "CCa": "CCa"}
    order = ["PP", "PSOE", "VOX", "SUMAR", "ERC", "EH Bildu", "PNV", "JUNTS", "BNG", "UPN", "CCa"]
    max_party = 150
    seats, ranges = [], []
    for p in order:
        sc = e.get("scenario", {}).get(p)
        if not sc:
            continue
        base = e.get("baseline", {}).get(p, 0)
        seats.append({"label": labels.get(p, p), "base": base, "p50": sc["p50"], "base_pct": round(base / max_party * 100, 2), "p50_pct": round(sc["p50"] / max_party * 100, 2)})
        ranges.append({"label": labels.get(p, p), "p10": sc["p10"], "p50": sc["p50"], "p90": sc["p90"], "left": round(sc["p10"] / max_party * 100, 2), "width": round((sc["p90"] - sc["p10"]) / max_party * 100, 2), "dot": round(sc["p50"] / max_party * 100, 2)})
    block_labels = {"PP+VOX": "PP + VOX", "PSOE+SUMAR": "PSOE + Sumar", "PSOE+SUMAR+TERRITORIALES": "PSOE + Sumar + territoriales"}
    max_blocks = 220
    blocks = []
    for name, b in e.get("blocks", {}).items():
        blocks.append({"label": block_labels.get(name, name.replace("+", " + ")), "p10": b["p10"], "p50": b["p50"], "p90": b["p90"], "left": round(b["p10"] / max_blocks * 100, 2), "width": round((b["p90"] - b["p10"]) / max_blocks * 100, 2), "dot": round(b["p50"] / max_blocks * 100, 2), "p50_pct": round(b["p50"] / max_blocks * 100, 2), "threshold": round(176 / max_blocks * 100, 2)})
    return {"seats": seats, "ranges": ranges, "blocks": blocks}

def build_gobernabilidad(congreso: dict) -> dict:
    """Aritmética de investidura sobre el Congreso oficial de 2023.

    No es una proyección ni una probabilidad: solo suma escaños reales y
    muestra cuántos faltan para 176. Los pactos no se modelan.
    """
    punto = (congreso.get("elecciones") or {}).get("2023-07-23") or {}
    escanos = (punto.get("nacional") or {}).get("escanos") or punto.get("escanos") or {}
    labels = {
        "PP": "PP", "PSOE": "PSOE", "VOX": "VOX", "SUMAR": "Sumar",
        "ERC": "ERC", "JUNTS": "Junts", "EH Bildu": "EH Bildu",
        "PNV": "PNV", "CCa": "CCa", "BNG": "BNG", "UPN": "UPN",
    }
    order = ["PP", "PSOE", "VOX", "SUMAR", "ERC", "JUNTS", "EH Bildu", "PNV", "CCa", "BNG", "UPN"]
    territorial = {"ERC", "JUNTS", "EH Bildu", "PNV", "CCa", "BNG", "UPN"}
    parties = [
        {"key": k, "party": labels.get(k, k), "seats": int(escanos.get(k, 0)),
         "territorial": k in territorial}
        for k in order if k in escanos
    ]
    by = {p["key"]: p["seats"] for p in parties}
    scenarios = []
    for label, keys in [
        ("PP + VOX", ["PP", "VOX"]),
        ("PSOE + Sumar", ["PSOE", "SUMAR"]),
        ("PSOE + Sumar + ERC + Junts", ["PSOE", "SUMAR", "ERC", "JUNTS"]),
        ("PSOE + Sumar + ERC + Junts + PNV", ["PSOE", "SUMAR", "ERC", "JUNTS", "PNV"]),
        ("PSOE + Sumar + ERC + Junts + PNV + EH Bildu", ["PSOE", "SUMAR", "ERC", "JUNTS", "PNV", "EH Bildu"]),
        ("PP + VOX + PNV", ["PP", "VOX", "PNV"]),
        ("PP + VOX + Junts", ["PP", "VOX", "JUNTS"]),
    ]:
        seats = sum(by.get(k, 0) for k in keys)
        scenarios.append({"label": label, "parties": keys, "seats": seats,
                          "needed": max(0, 176 - seats), "above": max(0, seats - 176)})
    return {
        "baseline": "2023-07-23",
        "source": (congreso.get("meta") or {}).get("fuente", "Ministerio del Interior"),
        "source_url": (congreso.get("meta") or {}).get("fuente_url", ""),
        "license": (congreso.get("meta") or {}).get("licencia", ""),
        "threshold": 176,
        "total": sum(by.values()),
        "parties": parties,
        "territorial_seats": sum(p["seats"] for p in parties if p["territorial"]),
        "scenarios": scenarios,
    }


def write_gobernabilidad_data(data: dict) -> None:
    if not data:
        return
    os.makedirs(os.path.join(OUT, "data"), exist_ok=True)
    with open(os.path.join(OUT, "data", "gobernabilidad.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def build_resultados_2023(n: dict) -> list:
    votes = n.get("votos", {})
    seats = n.get("escanos", {})
    if not votes or not seats:
        return []
    vtot = sum(votes.values()) or 1
    stot = sum(seats.values()) or 1
    rows = []
    for party in sorted(set(votes) | set(seats), key=lambda k: (-seats.get(k, 0), -votes.get(k, 0), k)):
        v = votes.get(party, 0)
        e = seats.get(party, 0)
        vp = 100.0 * v / vtot
        ep = 100.0 * e / stot
        rows.append({
            "party": party, "votes": v, "seats": e,
            "vote_pct": round(vp, 2), "seat_pct": round(ep, 2),
            "diff": round(ep - vp, 2),
        })
    return rows


def build_escanos_chart(provincias: list) -> str:
    if not provincias:
        return ""
    rows = sorted(provincias, key=lambda p: p["electores_por_escanos"])
    W, row_h, pad_l, pad_r, pad_t = 760, 13, 132, 78, 12
    H = pad_t + row_h * len(rows) + 6
    vmax = max(p["electores_por_escanos"] for p in rows) or 1
    scale = (W - pad_l - pad_r) / vmax
    parts = [f'<svg class="chart" viewBox="0 0 {W} {H}" role="img" aria-label="Electores por escaño en cada provincia">']
    for i, p in enumerate(rows):
        y = pad_t + i * row_h
        w = p["electores_por_escanos"] * scale
        color = "#ff5a1f" if p["nombre"] in ("Madrid", "Barcelona") else ("#3ddc97" if p["nombre"] in ("Teruel", "Soria") else "#8ec5ff")
        parts.append(f'<text x="{pad_l-6}" y="{y+10}" text-anchor="end" fill="var(--muted)" font-size="9.5">{p["nombre"][:20]}</text>')
        parts.append(f'<rect x="{pad_l}" y="{y+1}" width="{w:.1f}" height="9" rx="2" fill="{color}" opacity="0.85"/>')
        parts.append(f'<text x="{pad_l+w+5:.1f}" y="{y+10}" fill="var(--muted)" font-size="9">{fmt_miles(p["electores_por_escanos"])}</text>')
    parts.append("</svg>")
    return "".join(parts)


def _norm_provincia(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    s = s.replace("/", " ").replace("-", " ")
    return " ".join(s.split())


def build_escanos_gap_chart(provincias: list) -> str:
    """Barras de los extremos de electores por escaño (no es voto ponderado)."""
    if not provincias:
        return ""
    rows = sorted(provincias, key=lambda p: p["electores_por_escanos"])
    small, large = rows[:4], rows[-4:][::-1]
    selected = small + large
    W, row_h, pad_l, pad_r, pad_t = 760, 27, 122, 82, 12
    H = pad_t + row_h * len(selected) + 4
    vmax = max(p["electores_por_escanos"] for p in selected) or 1
    scale = (W - pad_l - pad_r) / vmax
    parts = [
        f'<svg class="chart" viewBox="0 0 {W} {H}" role="img" '
        'aria-label="Electores por escaño: extremos provinciales">'
    ]
    for i, p in enumerate(selected):
        y = pad_t + i * row_h
        w = max(4.0, p["electores_por_escanos"] * scale)
        color = "#ff5a1f" if p in large else "#3ddc97"
        parts.append(
            f'<text x="{pad_l-6}" y="{y+12}" text-anchor="end" fill="var(--muted)" font-size="10">'
            f'{p["nombre"][:19]}</text>'
        )
        parts.append(
            f'<rect x="{pad_l}" y="{y+3}" width="{w:.1f}" height="11" rx="2" fill="{color}" opacity="0.86"/>'
        )
        parts.append(
            f'<text x="{pad_l+w+6:.1f}" y="{y+12}" fill="var(--muted)" font-size="9.5">'
            f'{fmt_miles(p["electores_por_escanos"])}</text>'
        )
    parts.append("</svg>")
    return "".join(parts)


def build_claves_estructura(circ_pages: list, censo: dict, escanos: dict) -> dict:
    """Datos de la tarjeta 06: CERA y nuevos electores frente al margen del último escaño."""
    cera = {_norm_provincia(p.get("nombre")): p.get("cera", 0) for p in censo.get("provincias", [])}
    nuevos = {_norm_provincia(p.get("nombre")): p.get("desde_2023", 0) for p in censo.get("nuevos_provincia", [])}
    rows = []
    for p in circ_pages:
        key = _norm_provincia(p.get("nombre"))
        if key not in cera or key not in nuevos:
            continue
        marginal = ((p.get("marginales") or {}).get("2023-07-23") or {})
        margin = marginal.get("margen_votos")
        if margin is None or margin <= 0:
            continue
        rows.append({
            "name": p.get("nombre"),
            "cera": cera[key],
            "new": nuevos[key],
            "margin": margin,
            "cera_ratio": cera[key] / margin,
            "new_ratio": nuevos[key] / margin,
        })
    both = [r for r in rows if r["cera"] > r["margin"] and r["new"] > r["margin"]]
    top = sorted(both, key=lambda r: r["new_ratio"], reverse=True)[:5]
    ep = sorted(escanos.get("provincias", []) or [], key=lambda p: p["electores_por_escanos"])
    gap_min = ep[0] if ep else None
    gap_max = ep[-1] if ep else None
    return {
        "n_margin": len(rows),
        "both": len(both),
        "cera_over": sum(1 for r in rows if r["cera"] > r["margin"]),
        "new_over": sum(1 for r in rows if r["new"] > r["margin"]),
        "top": top,
        "top_max": max((r["new_ratio"] for r in top), default=1),
        "gap_min": gap_min,
        "gap_max": gap_max,
        "gap_ratio": (gap_max["electores_por_escanos"] / gap_min["electores_por_escanos"]) if gap_min and gap_max and gap_min["electores_por_escanos"] else None,
    }


def build_participacion_chart(rows: list) -> str:
    if len(rows) < 2:
        return ""
    W, H = 760, 320
    pad_l, pad_r, pad_t, pad_b = 46, 20, 22, 40
    iw, ih = W - pad_l - pad_r, H - pad_t - pad_b
    vmin, vmax = 60.0, 82.0

    def x(i):
        return pad_l + iw * i / (len(rows) - 1)

    def y(v):
        return pad_t + ih * (1 - (v - vmin) / (vmax - vmin))

    parts = [f'<svg class="chart" viewBox="0 0 {W} {H}" role="img" aria-label="Participación en las elecciones generales">']
    for g in range(5):
        val = vmin + (vmax - vmin) * g / 4
        yy = y(val)
        parts.append(f'<line x1="{pad_l}" y1="{yy:.1f}" x2="{W-pad_r}" y2="{yy:.1f}" stroke="var(--line)" stroke-width="1"/>')
        parts.append(f'<text x="6" y="{yy+4:.1f}" fill="var(--muted)" font-size="11">{val:.0f}%</text>')
    coords = [(x(i), y(r["participacion"])) for i, r in enumerate(rows)]
    dpath = "M " + " L ".join(f"{cx:.1f},{cy:.1f}" for cx, cy in coords)
    parts.append(f'<path d="{dpath}" fill="none" stroke="#ff5a1f" stroke-width="2.2"/>')
    parts.append("".join(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="3.2" fill="#ff5a1f"/>' for cx, cy in coords))
    for i, r in enumerate(rows):
        lbl = r["eleccion"]
        if lbl.startswith("2019 ("):
            lbl = "2019a" if "abr" in lbl else "2019n"
        parts.append(f'<text x="{x(i):.1f}" y="{H-12}" fill="var(--muted)" font-size="10" text-anchor="middle">{lbl}</text>')
    # etiquetas: primero, último, mínimo y máximo
    labelled = {0, len(rows) - 1}
    imax = max(range(len(rows)), key=lambda i: rows[i]["participacion"])
    imin = min(range(len(rows)), key=lambda i: rows[i]["participacion"])
    labelled |= {imax, imin}
    for i in sorted(labelled):
        cx, cy = coords[i]
        dy = -8 if i not in (imin,) else 16
        parts.append(f'<text x="{cx:.1f}" y="{cy+dy:.1f}" fill="var(--fg)" font-size="11" text-anchor="middle">{fmt_pct(rows[i]["participacion"])}%</text>')
    parts.append("</svg>")
    return "".join(parts)


def build_sparklines(series: dict, parties: list) -> str:
    """Minigráficos por partido: línea = MA 14 d; puntos = sondeos; cifra = MA última."""
    order = [p["party"] for p in parties][:6]
    panels = []
    for party in order:
        pts = series.get(party, [])
        if not pts:
            continue
        summary = spark_summary(pts)
        ma = summary["ma"]
        if not ma:
            continue
        dates = [m["date"] for m in ma]
        values = [m["value"] for m in ma]
        W, H, pad = 300, 110, 12
        vmin, vmax = min(values), max(values)
        if vmax == vmin:
            vmax += 0.2
            vmin -= 0.2
        span = vmax - vmin
        n = max(1, len(dates) - 1)

        def X(i):
            return pad + (W - 2 * pad) * i / n

        def Y(v):
            return H - pad - (H - 2 * pad) * (v - vmin) / span

        coords = [(X(i), Y(m["value"])) for i, m in enumerate(ma)]
        dpath = "M " + " L ".join(f"{cx:.1f},{cy:.1f}" for cx, cy in coords)
        color = CHART_COLORS[order.index(party) % len(CHART_COLORS)]
        idx = {d: i for i, d in enumerate(dates)}
        dots = "".join(
            f'<circle cx="{X(idx[p["date"]]):.1f}" cy="{Y(p["value"]):.1f}" r="1.7" fill="{color}" opacity="0.55"/>'
            for p in pts if p["date"] in idx
        )
        delta = summary["delta"]
        cls = "up" if delta > 0.05 else ("down" if delta < -0.05 else "flat")
        sign = "+" if delta > 0 else ""
        panels.append(
            f'<div class="spark">'
            f'<div class="sparkhead"><span>{party_label(party)}</span><b>{summary["last"]:.1f}%</b></div>'
            f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Media móvil de {party_label(party)}">'
            f'<path d="{dpath}" fill="none" stroke="{color}" stroke-width="2.2"/>{dots}</svg>'
            f'<div class="sparkfoot"><span>{dates[0][5:].replace("-", "/")}</span>'
            f'<span class="delta {cls}">{sign}{delta:.1f} pts</span>'
            f'<span>{dates[-1][5:].replace("-", "/")}</span></div>'
            f"</div>"
        )
    return '<div class="sparks">' + "".join(panels) + "</div>" if panels else ""


def write_censo_data(censo: dict) -> None:
    import csv as _csv

    if not censo:
        return
    data_dir = os.path.join(OUT, "data")
    os.makedirs(data_dir, exist_ok=True)
    with open(os.path.join(data_dir, "censo-2026.json"), "w", encoding="utf-8") as f:
        json.dump(censo, f, ensure_ascii=False, indent=2)

    def dump(name, keys, rows):
        with open(os.path.join(data_dir, name), "w", encoding="utf-8", newline="") as f:
            w = _csv.writer(f)
            w.writerow(keys)
            for r in rows:
                w.writerow([r.get(k, "") for k in keys])

    dump("censo-provincias.csv", ["codigo", "nombre", "cer", "cera", "total"], censo.get("provincias", []))
    dump("censo-edad.csv", ["grupo", "mujeres", "hombres", "total"], censo.get("edad_sexo", []))
    dump("censo-nuevos.csv", ["codigo", "nombre", "desde_2023", "desde_2024"], censo.get("nuevos_provincia", []))
    dump("censo-cera.csv", ["codigo", "pais", "electores"], censo.get("cera_paises", []))


def write_cis3586_data(data: dict) -> None:
    if not data:
        return
    os.makedirs(os.path.join(OUT, "data"), exist_ok=True)
    with open(os.path.join(OUT, "data", "cis-3586-2026.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def write_m4_data(m4: dict) -> None:
    if not m4:
        return
    os.makedirs(os.path.join(OUT, "data"), exist_ok=True)
    with open(os.path.join(OUT, "data", "cis-m4-2026.json"), "w", encoding="utf-8") as f:
        json.dump(m4, f, ensure_ascii=False, indent=2)
    src = "data/cis_m4_2023.csv"
    if os.path.exists(src):
        with open(src, encoding="utf-8") as f:
            data = f.read()
        with open(os.path.join(OUT, "data", "cis-m4-2023.csv"), "w", encoding="utf-8") as f:
            f.write(data)


def write_meteo_data(meteo: dict) -> None:
    if not meteo:
        return
    import csv as _csv
    data_dir = os.path.join(OUT, "data")
    os.makedirs(data_dir, exist_ok=True)
    with open(os.path.join(data_dir, "meteo-electoral.json"), "w", encoding="utf-8") as f:
        json.dump(meteo, f, ensure_ascii=False, indent=2)
    rows = build_meteo_rows(meteo)
    with open(os.path.join(data_dir, "meteo-electoral.csv"), "w", encoding="utf-8", newline="") as f:
        w = _csv.writer(f)
        w.writerow(["fecha", "n_estaciones", "prec_media", "lluvia_pct", "tmax_media"])
        for r in rows:
            w.writerow([r["fecha"], r["n_estaciones"], r["prec_media"], r["lluvia_pct"], r["tmax_media"]])
    with open(os.path.join(data_dir, "meteo-electoral-provincias.csv"), "w", encoding="utf-8", newline="") as f:
        w = _csv.writer(f)
        w.writerow(["fecha", "provincia", "n", "prec_media", "prec_max", "lluvia_pct", "tmax_media", "tmin_media", "viento_media"])
        for date, e in sorted(meteo.get("elecciones", {}).items()):
            for name, p in sorted(e.get("provincias", {}).items()):
                if not p.get("n"):
                    continue
                w.writerow([date, name, p.get("n"), p.get("prec_media"), p.get("prec_max"),
                            p.get("lluvia_pct"), p.get("tmax_media"), p.get("tmin_media"), p.get("viento_media")])


def write_m5_data(m5: dict) -> None:
    if not m5:
        return
    os.makedirs(os.path.join(OUT, "data"), exist_ok=True)
    with open(os.path.join(OUT, "data", "m5-results.json"), "w", encoding="utf-8") as f:
        json.dump(m5, f, ensure_ascii=False, indent=2)


def write_congreso_web(prov_part: dict, congreso: dict) -> None:
    if not prov_part:
        return
    data_dir = os.path.join(OUT, "data")
    os.makedirs(data_dir, exist_ok=True)
    with open(os.path.join(data_dir, "participacion-provincial.json"), "w", encoding="utf-8") as f:
        json.dump(prov_part, f, ensure_ascii=False, indent=2)
    n = congreso.get("elecciones", {}).get("2023-07-23", {}).get("nacional", {})
    rows = build_resultados_2023(n)
    if rows:
        import csv as _csv
        with open(os.path.join(data_dir, "resultados-2023.csv"), "w", encoding="utf-8", newline="") as f:
            w = _csv.writer(f)
            w.writerow(["partido", "votos", "pct_voto", "escanos", "pct_escanos", "diferencia_pp"])
            for r in rows:
                w.writerow([r["party"], r["votes"], r["vote_pct"], r["seats"], r["seat_pct"], r["diff"]])
        with open(os.path.join(data_dir, "resultados-2023.json"), "w", encoding="utf-8") as f:
            json.dump({"nacional": n, "filas": rows}, f, ensure_ascii=False, indent=2)


def _norm_name(value: str) -> str:
    import unicodedata
    text = unicodedata.normalize("NFKD", value or "").encode("ascii", "ignore").decode().lower()
    return " ".join(text.replace("/", " ").replace("-", " ").split())


def write_municipios_data(circ_pages: list, censo: dict) -> None:
    """Genera el buscador municipio→provincia sin crear 8.000 páginas."""
    src = "data/municipios_ine.csv"
    if not os.path.exists(src):
        return
    by_name = {_norm_name(p.get("nombre")): p for p in circ_pages}
    prov_by_code = {}
    for p in censo.get("provincias", []):
        page = by_name.get(_norm_name(p.get("nombre")))
        if not page:
            continue
        res = (page.get("resultados") or [{}])[0]
        top = []
        for c in (res.get("candidaturas") or [])[:6]:
            top.append({
                "party": c.get("acronimo") or c.get("etiqueta") or "?",
                "pct": round(float(c.get("pct") or 0), 2),
                "seats": int(c.get("escanos") or 0),
            })
        prov_by_code[str(p.get("codigo"))] = {
            "code": str(p.get("codigo")),
            "name": page.get("nombre"),
            "slug": page.get("slug"),
            "seats": int(page.get("escanos_2026") or 0),
            "electores": int(page.get("electores_2026") or 0),
            "participacion_2023": page.get("participacion_2023"),
            "top_2023": top,
        }
    municipios = []
    with open(src, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            code = (row.get("codigo") or "").strip()
            name = (row.get("nombre") or "").strip()
            if len(code) < 2 or not name or code[:2] not in prov_by_code:
                continue
            municipios.append({"code": code, "name": name, "province": code[:2]})
    data_dir = os.path.join(OUT, "data")
    os.makedirs(data_dir, exist_ok=True)
    with open(os.path.join(data_dir, "provincias-2023.json"), "w", encoding="utf-8") as f:
        json.dump({k: prov_by_code[k] for k in sorted(prov_by_code)}, f, ensure_ascii=False, separators=(",", ":"))
    with open(os.path.join(data_dir, "municipios.json"), "w", encoding="utf-8") as f:
        json.dump(municipios, f, ensure_ascii=False, separators=(",", ":"))
    vivienda = {}
    viv_src = "data/municipios_vivienda.csv"
    if os.path.exists(viv_src):
        with open(viv_src, encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                code = (row.get("codigo") or "").strip()
                if len(code) != 5:
                    continue
                try:
                    vivienda[code] = {
                        "eur_m2": round(float(row["eur_m2"]), 2),
                        "p25": round(float(row["p25"]), 2),
                        "p75": round(float(row["p75"]), 2),
                        "anio": int(row["anio"]),
                    }
                except (KeyError, TypeError, ValueError):
                    continue
        with open(os.path.join(data_dir, "municipios-vivienda.json"), "w", encoding="utf-8") as f:
            json.dump(vivienda, f, ensure_ascii=False, separators=(",", ":"))
    poblacion = {}
    pop_src = "data/municipios_poblacion.csv"
    if os.path.exists(pop_src):
        with open(pop_src, encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                code = (row.get("codigo") or "").strip()
                if len(code) != 5:
                    continue
                try:
                    poblacion[code] = {
                        "pob_2016": int(row["pob_2016"]) if row.get("pob_2016") else None,
                        "pob_2025": int(row["pob_2025"]),
                        "var_2016_2025": float(row["var_2016_2025"]) if row.get("var_2016_2025") else None,
                    }
                except (KeyError, TypeError, ValueError):
                    continue
        with open(os.path.join(data_dir, "municipios-poblacion.json"), "w", encoding="utf-8") as f:
            json.dump(poblacion, f, ensure_ascii=False, separators=(",", ":"))
    print(f"municipios ok · {len(municipios)} · provincias {len(prov_by_code)} · vivienda {len(vivienda)} · población {len(poblacion)}")


def write_resultados_data(data: dict) -> None:
    if not data:
        return
    os.makedirs(os.path.join(OUT, "data"), exist_ok=True)
    with open(os.path.join(OUT, "data", "resultados-29n.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def write_auditoria_data() -> None:
    os.makedirs(os.path.join(OUT, "data"), exist_ok=True)
    for src, dst in (
        (ROOT / "data" / "auditoria_sondeos_20261117.csv", "auditoria-sondeos-20261117.csv"),
        (ROOT / "data" / "auditoria_trackings_20261117.csv", "auditoria-trackings-20261117.csv"),
    ):
        if src.exists():
            shutil.copyfile(src, os.path.join(OUT, "data", dst))


def write_trackings_data(latest: dict) -> None:
    rows = latest.get("tracking_registry") or []
    if not rows:
        return
    os.makedirs(os.path.join(OUT, "data"), exist_ok=True)
    payload = {
        "updated_at": latest.get("updated_at"),
        "n": len(rows),
        "note": "Registro separado de trackings. No entra en la media.",
        "trackings": rows,
    }
    with open(os.path.join(OUT, "data", "trackings.json"), "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)


def write_robustez_data(latest: dict) -> None:
    os.makedirs(os.path.join(OUT, "data"), exist_ok=True)
    keys = ("party", "mean", "mean_simple", "median", "min", "max", "n", "mean_sin_cis",
            "median_sin_cis", "min_sin_cis", "max_sin_cis", "n_sin_cis",
            "mean_sin_cis_45d", "n_sin_cis_45d", "n_houses", "iqr")
    payload = {
        "generado": latest.get("updated_at"),
        "n_polls": latest.get("n_polls"),
        "n_houses": (latest.get("health") or {}).get("n_pollsters", 0),
        "n_pollsters": (latest.get("health") or {}).get("n_pollsters", 0),
        "n_polls_sin_cis": latest.get("n_polls_sin_cis"),
        "health": latest.get("health", {}),
        "excluded_trackings": latest.get("excluded_trackings", []),
        "tracking_latest": latest.get("tracking_latest", []),
        "parties": [
            {k: p.get(k) for k in keys}
            for p in latest.get("parties", [])
            if _fa_aggregate_visible() or p.get("party") != "SUMAR"
        ],
        "fa_aggregate_visible": _fa_aggregate_visible(),
        "weights": latest.get("weights"),
        "house_latest": latest.get("house_latest", []),
        "house_latest_sorted": sorted(latest.get("house_latest", []), key=lambda r: (r.get("pp") is None, -(r.get("pp") or 0))),
        "nota": "Sensibilidad y dispersion del dato; no es una puntuacion ni un pronostico.",
    }
    with open(os.path.join(OUT, "data", "robustez.json"), "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)



def write_cis_3584_data(data: dict | None) -> None:
    if not data:
        return
    os.makedirs(os.path.join(OUT, "data"), exist_ok=True)
    with open(os.path.join(OUT, "data", "cis-3584.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    with open(os.path.join(OUT, "data", "cis-3584.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["party", "pct", "direct_pct", "seats_min", "seats_max"])
        for row in data.get("vote_estimate", []):
            w.writerow([row.get("party"), row.get("pct"), row.get("direct_pct"), row.get("seats_min"), row.get("seats_max")])


def write_repro_data(version: str, build_ts: str, build_date: str, build_commit: str, latest: dict) -> None:
    """Estado, changelog y copia versionada de los datos públicos."""
    data_dir = os.path.join(OUT, "data")
    v1 = os.path.join(data_dir, "v1")
    os.makedirs(v1, exist_ok=True)

    def sha(rel):
        path = os.path.join(OUT, rel) if rel.startswith("data/") else rel
        if not os.path.isfile(path):
            return None
        h = hashlib.sha256()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(1024 * 1024), b""):
                h.update(chunk)
        return h.hexdigest()

    files = {
        "data/latest.json": sha("data/latest.json"),
        "data/robustez.json": sha("data/robustez.json"),
        "data/polls_history.csv": sha("data/polls_history.csv"),
    }
    pre_src = ROOT / "data" / "pre_registro.json"
    pre_dst = Path(data_dir) / "pre-registro.json"
    pre_hash = None
    if pre_src.exists():
        shutil.copyfile(pre_src, pre_dst)
        pre_hash = sha("data/pre-registro.json")
    snap_path = os.path.join(data_dir, "snapshots.json")
    snapshots = []
    if os.path.isfile(snap_path):
        try:
            with open(snap_path, encoding="utf-8") as f:
                snapshots = json.load(f)
        except Exception:
            snapshots = []
    prev_hash = snapshots[-1].get("hash") if snapshots else None
    base = {
        "date": build_date,
        "build": build_ts,
        "latest_sha256": files["data/latest.json"],
        "robustez_sha256": files["data/robustez.json"],
        "polls_sha256": files["data/polls_history.csv"],
        "prev_hash": prev_hash,
    }
    snap_hash = hashlib.sha256(json.dumps(base, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()
    snapshots.append({**base, "hash": snap_hash})
    snapshots = snapshots[-365:]
    with open(snap_path, "w", encoding="utf-8") as f:
        json.dump(snapshots, f, ensure_ascii=False, indent=2)
    snapshot = {"date": build_date, "hash": snap_hash, "prev_hash": prev_hash}
    status = {
        "version": version,
        "build": build_ts,
        "date": build_date,
        "commit": build_commit,
        "generated_at": latest.get("updated_at_iso") or datetime.now(TZ).isoformat(),
        "n_polls": latest.get("n_polls"),
        "n_pollsters": (latest.get("health") or {}).get("n_pollsters"),
        "window_days": latest.get("window_days"),
        "files": files,
        "sources": [
            {"source": s.get("source"), "share_pct": s.get("share_pct"), "n_polls": s.get("n_polls")}
            for s in (latest.get("weights") or {}).get("sources", [])
        ],
        "snapshot": snapshot,
        "pre_registro": {
            "sha256": pre_hash,
            "metric_freeze_at": "2026-11-13T23:59:59+01:00",
            "data_cutoff_at": PRE_DATA_CUTOFF_LABEL,
            "snapshot_frozen": PRE_SNAPSHOT_MARKER.exists(),
        },
        "nota": "Hashes SHA-256 de los ficheros publicados y cadena diaria en data/snapshots.json; no incluye datos personales.",
    }
    with open(os.path.join(data_dir, "status.json"), "w", encoding="utf-8") as f:
        json.dump(status, f, ensure_ascii=False, indent=2)

    for rel in ("latest.json", "robustez.json"):
        src = os.path.join(data_dir, rel)
        if os.path.isfile(src):
            shutil.copyfile(src, os.path.join(v1, rel))
    shutil.copyfile(os.path.join(data_dir, "status.json"), os.path.join(v1, "status.json"))
    schema = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "title": "Elecciones 29N · latest.json",
        "type": "object",
        "required": ["updated_at", "n_polls", "parties", "weights", "hemicycle"],
        "properties": {
            "updated_at": {"type": "string"},
            "n_polls": {"type": "integer", "minimum": 0},
            "parties": {"type": "array"},
            "weights": {"type": ["object", "null"]},
            "hemicycle": {"type": "array"},
        },
    }
    with open(os.path.join(v1, "schema.json"), "w", encoding="utf-8") as f:
        json.dump(schema, f, ensure_ascii=False, indent=2)

    cl_path = os.path.join(data_dir, "changelog.json")
    entries = []
    if os.path.isfile(cl_path):
        try:
            with open(cl_path, encoding="utf-8") as f:
                entries = json.load(f)
        except Exception:
            entries = []
    entry = {
        "build": build_ts,
        "date": build_date,
        "commit": build_commit,
        "n_polls": latest.get("n_polls"),
        "files": files,
        "snapshot_hash": snapshot["hash"],
    }
    last = entries[-1] if entries else {}
    if (last.get("commit") != build_commit
            or (last.get("files") or {}).get("data/latest.json") != files["data/latest.json"]):
        entries.append(entry)
    entries = entries[-100:]
    with open(cl_path, "w", encoding="utf-8") as f:
        json.dump(entries, f, ensure_ascii=False, indent=2)

def append_snapshot_rss() -> None:
    """Añade el último snapshot encadenado al RSS de cambios."""
    from email.utils import format_datetime
    from xml.sax.saxutils import escape
    snap_path = os.path.join(OUT, "data", "snapshots.json")
    rss_path = os.path.join(OUT, "cambios.xml")
    if not (os.path.isfile(snap_path) and os.path.isfile(rss_path)):
        return
    try:
        with open(snap_path, encoding="utf-8") as f:
            snaps = json.load(f)
        if not snaps:
            return
        snap = snaps[-1]
        digest = snap.get("hash", "")
        guid = "snapshot-" + str(snap.get("date")) + "-" + digest[:12]
        with open(rss_path, encoding="utf-8") as f:
            xml = f.read()
        if guid in xml:
            return
        item = (
            "  <item>"
            f"<title>{escape('Snapshot diario · ' + str(snap.get('date')) + ' · ' + digest[:12])}</title>"
            f"<link>{SITE_URL}/data/snapshots.json</link>"
            f'<guid isPermaLink="false">{escape(guid)}</guid>'
            f"<pubDate>{format_datetime(datetime.now(TZ))}</pubDate>"
            f"<description>{escape('SHA-256 ' + digest + ' · prev ' + str(snap.get('prev_hash')))}</description>"
            "</item>"
        )
        xml = xml.replace("</channel>", item + "\n</channel>")
        with open(rss_path, "w", encoding="utf-8") as f:
            f.write(xml)
    except Exception:
        return


def write_escanos_data(data: dict) -> None:
    import csv as _csv

    rows = data.get("provincias", [])
    if not rows:
        return
    os.makedirs(os.path.join(OUT, "data"), exist_ok=True)
    with open(os.path.join(OUT, "data", "escanos-2026.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    with open(os.path.join(OUT, "data", "escanos-2026.csv"), "w", encoding="utf-8", newline="") as f:
        w = _csv.writer(f)
        w.writerow(["provincia", "escanos", "electores", "electores_por_escanos"])
        for r in rows:
            w.writerow([r["nombre"], r["escanos"], r["electores"], r["electores_por_escanos"]])


def write_congreso_oficial_data(oficial: dict) -> None:
    if not oficial:
        return
    data_dir = os.path.join(OUT, "data")
    os.makedirs(data_dir, exist_ok=True)
    with open(os.path.join(data_dir, "congreso-oficial.json"), "w", encoding="utf-8") as f:
        json.dump(oficial, f, ensure_ascii=False, indent=2)


def write_participacion_data(data: dict) -> None:
    import csv as _csv

    rows = data.get("elecciones", [])
    if not rows:
        return
    os.makedirs(os.path.join(OUT, "data"), exist_ok=True)
    with open(os.path.join(OUT, "data", "participacion.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    with open(os.path.join(OUT, "data", "participacion.csv"), "w", encoding="utf-8", newline="") as f:
        w = _csv.writer(f)
        w.writerow(["eleccion", "year", "participacion", "fuente_url"])
        for r in rows:
            w.writerow([r["eleccion"], r["year"], r["participacion"], r["fuente_url"]])


def build_webpage_jsonld(name: str, path: str, desc: str) -> str:
    data = {
        "@context": "https://schema.org",
        "@type": "WebPage",
        "name": name,
        "url": SITE_URL + path,
        "description": desc,
        "inLanguage": "es-ES",
    }
    return json.dumps(data, ensure_ascii=False)


def _dataset(name: str, path: str, desc: str, distributions: list, temporal: str, source: str, spatial: str = "ES") -> str:
    data = {
        "@context": "https://schema.org",
        "@type": "Dataset",
        "name": name,
        "url": SITE_URL + path,
        "description": desc,
        "creator": {"@type": "Person", "name": "Miguel Castillo", "url": SITE_URL},
        "license": "https://www.gnu.org/licenses/agpl-3.0.html",
        "isAccessibleForFree": True,
        "dateModified": datetime.now(TZ).isoformat(),
        "temporalCoverage": temporal,
        "spatialCoverage": spatial,
        "sourceOrganization": {"@type": "Organization", "name": source},
        "distribution": [
            {"@type": "DataDownload", "contentUrl": SITE_URL + u, "encodingFormat": fmt}
            for u, fmt in distributions
        ],
    }
    return json.dumps(data, ensure_ascii=False)


def build_participacion_jsonld() -> str:
    return _dataset(
        "Participación en las elecciones generales 1979–2023", "/participacion.html",
        "Serie nacional y provincial de participación sobre censo, con enlace a la JEC.",
        [("/data/participacion.json", "application/json"), ("/data/participacion.csv", "text/csv"),
         ("/data/participacion-provincial.json", "application/json")],
        "1979/2023", "Junta Electoral Central",
    )


def build_territorio_jsonld() -> str:
    return _dataset(
        "Escaños por provincia y votos↔escaños 2023", "/territorio.html",
        "Asignación oficial de escaños por circunscripción, electores por escaño y resultados de 2023.",
        [("/data/escanos-2026.json", "application/json"), ("/data/escanos-2026.csv", "text/csv"),
         ("/data/resultados-2023.json", "application/json"), ("/data/resultados-2023.csv", "text/csv")],
        "2023/2026", "BOE y Ministerio del Interior",
    )


def build_factores_jsonld() -> str:
    return _dataset(
        "M5 · Meteorología y participación", "/factores.html",
        "Panel provincia × elección con participación del Interior y meteorología de AEMET; asociación observacional, no causal.",
        [("/data/m5-results.json", "application/json"), ("/data/meteo-electoral.json", "application/json"),
         ("/data/meteo-electoral.csv", "text/csv")],
        "1977/2023", "AEMET y Ministerio del Interior",
    )


def build_cis3586_jsonld() -> str:
    return _dataset(
        "CIS 3586 · contexto preelectoral del 29N", "/contexto-cis-3586.html",
        "Ficha del estudio CIS 3586: campo 30-oct a 11-nov-2026, 8.044 entrevistas, intención de voto nacional y límites. No es resultado oficial ni entra en la media congelada.",
        [("/data/cis-3586-2026.json", "application/json")],
        "2026", "Centro de Investigaciones Sociológicas (CIS)",
    )


def build_m4_jsonld() -> str:
    return _dataset(
        "CIS 3582 · Voto declarado en 2023 por grupos", "/comportamiento.html",
        "Recuerdo de voto en 2023 por edad, sexo e ideología, con muestra por celda y celdas n<30 suprimidas.",
        [("/data/cis-m4-2026.json", "application/json"), ("/data/cis-m4-2023.csv", "text/csv")],
        "2023/2026", "Centro de Investigaciones Sociológicas (CIS)",
    )


def build_person_jsonld() -> str:
    data = {
        "@context": "https://schema.org",
        "@type": "Person",
        "name": "Miguel Castillo",
        "url": SITE_URL + "/sobre-mi.html",
        "jobTitle": "Analista y desarrollador de datos abiertos",
        "description": "Autor del observatorio electoral 29N, del observatorio de amplificación (FIMI) y de otros proyectos de datos abiertos.",
        "email": "mailto:info.elecciones29n@pruebapublica.com",
        "sameAs": [
            "https://github.com/mcasrom",
            "https://mastodon.social/@viajeinteligencia",
            "https://bsky.app/profile/viajeinteligencia.bsky.social",
            "https://analisis.pruebapublica.com/",
        ],
    }
    return json.dumps(data, ensure_ascii=False)


def build_censo_jsonld(censo: dict) -> str:
    if not censo:
        return "[]"
    data = {
        "@context": "https://schema.org",
        "@type": "Dataset",
        "name": "Censo electoral · Elecciones Generales 29N 2026",
        "description": "Censo electoral de las elecciones generales del 29 de noviembre de 2026 por provincia, comunidad autónoma, sexo y grupo de edad, y residentes en el extranjero por país.",
        "url": SITE_URL + "/electorado.html",
        "creator": {"@type": "Person", "name": "Miguel Castillo", "url": SITE_URL},
        "license": "https://www.gnu.org/licenses/agpl-3.0.html",
        "isAccessibleForFree": True,
        "dateModified": censo.get("meta", {}).get("descargado", ""),
        "spatialCoverage": "ES",
        "temporalCoverage": "2026",
        "sourceOrganization": {"@type": "Organization", "name": "INE · Oficina del Censo Electoral"},
        "distribution": [
            {"@type": "DataDownload", "contentUrl": SITE_URL + "/data/censo-2026.json", "encodingFormat": "application/json"},
            {"@type": "DataDownload", "contentUrl": SITE_URL + "/data/censo-provincias.csv", "encodingFormat": "text/csv"},
            {"@type": "DataDownload", "contentUrl": SITE_URL + "/data/censo-edad.csv", "encodingFormat": "text/csv"},
        ],
    }
    return json.dumps(data, ensure_ascii=False)


def build_jsonld(parties: list, updated_at: str) -> str:
    dataset = {
        "@context": "https://schema.org",
        "@type": "Dataset",
        "name": "Media agregada de sondeos · Elecciones Generales 29N 2026",
        "description": SITE_DESC,
        "url": SITE_URL + "/",
        "creator": {"@type": "Person", "name": "Miguel Castillo", "url": SITE_URL},
        "license": "https://www.gnu.org/licenses/agpl-3.0.html",
        "isAccessibleForFree": True,
        "dateModified": updated_at,
        "temporalCoverage": "2026-09/2026-11",
        "spatialCoverage": "ES",
        "distribution": [
            {
                "@type": "DataDownload",
                "contentUrl": SITE_URL + "/data/latest.json",
                "encodingFormat": "application/json",
            }
        ],
    }
    website = {
        "@context": "https://schema.org",
        "@type": "WebSite",
        "name": SITE_NAME,
        "url": SITE_URL + "/",
        "inLanguage": "es-ES",
        "description": SITE_DESC,
    }
    faq = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": "¿Qué es la media agregada de sondeos?",
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": "Es la media de los sondeos publicados en los últimos 14 días con su rango mínimo–máximo. No es un pronóstico ni una estimación de intención de voto.",
                },
            },
            {
                "@type": "Question",
                "name": "¿Puedo publicar sondeos el 24–28 de noviembre de 2026?",
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": "No. La normativa electoral prohíbe publicar, difundir o reproducir sondeos del 24 al 28 de noviembre de 2026, ambos inclusive.",
                },
            },
            {
                "@type": "Question",
                "name": "¿De dónde salen los datos?",
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": "De sondeos publicados por Onda Cero y Electomanía (automáticas), y por El Mundo/Sigma Dos, El Español/SocioMétrica, La Razón/NC Report, elDiario/Ateneo del Dato y CIS (manuales verificadas), con enlace a la fuente y fecha. Se descartan sondeos autonómicos, adelantos sin serie completa y piezas sin ficha verificable.",
                },
            },
        ],
    }
    return json.dumps([website, dataset, faq], ensure_ascii=False)


CHART_COLORS = ["#ff5a1f", "#3ddc97", "#8ec5ff", "#f2c94c", "#bb6bd9", "#56ccf2"]


def _band(coords_lo, coords_hi) -> str:
    top = " L ".join(f"{x:.1f},{y:.1f}" for x, y in coords_hi)
    bot = " L ".join(f"{x:.1f},{y:.1f}" for x, y in reversed(coords_lo))
    return f"M {top} L {bot} Z"


def chart_legend(parties: list) -> list:
    return [
        {"party": party_label(p["party"]), "color": CHART_COLORS[i % len(CHART_COLORS)]}
        for i, p in enumerate(parties[:4])
    ]


def _empty_chart() -> str:
    return (
        '<svg class="chart" viewBox="0 0 760 320" role="img" '
        'aria-label="Sin datos suficientes"><text x="380" y="160" '
        'text-anchor="middle" fill="var(--muted)" font-size="14">'
        "Sin datos suficientes para dibujar la serie</text></svg>"
    )


def build_chart(series: dict, parties: list) -> str:
    """Gráfico de portada: 4 líneas de media móvil, sin nube de puntos.

    El detalle con puntos por sondeo vive en la pestaña Evolución. Aquí se
    busca lectura rápida: cuatro series, etiqueta al final y escala limpia.
    """
    if not series or not parties:
        return _empty_chart()

    order = [p["party"] for p in parties][:4]
    dates = sorted({d["date"] for vals in series.values() for d in vals})
    if not dates:
        return _empty_chart()

    W, H = 760, 320
    pad_l, pad_r, pad_t, pad_b = 52, 112, 24, 40
    iw, ih = W - pad_l - pad_r, H - pad_t - pad_b
    vals_all = [d["value"] for p in order for d in series.get(p, [])]
    if not vals_all:
        return _empty_chart()
    vmin = max(0, min(vals_all) - 2)
    vmax = max(vals_all) + 2

    def x(i: int) -> float:
        if len(dates) == 1:
            return pad_l + iw / 2
        return pad_l + (iw * i / (len(dates) - 1))

    def y(v: float) -> float:
        return pad_t + ih * (1 - (v - vmin) / (vmax - vmin))

    parts = [f'<svg class="chart" viewBox="0 0 {W} {H}" role="img" aria-label="Evolución de la media móvil por partido">']
    for g in range(5):
        val = vmin + (vmax - vmin) * g / 4
        yy = y(val)
        parts.append(f'<line x1="{pad_l}" y1="{yy:.1f}" x2="{W-pad_r}" y2="{yy:.1f}" stroke="var(--line)" stroke-width="1"/>')
        parts.append(f'<text x="6" y="{yy+4:.1f}" fill="var(--muted)" font-size="11">{val:.0f}%</text>')
    step = max(1, len(dates) // 7)
    for i, d in enumerate(dates):
        if i % step and i != len(dates) - 1:
            continue
        lbl = d[8:10] + "/" + d[5:7]
        parts.append(f'<text x="{x(i):.1f}" y="{H-10}" fill="var(--muted)" font-size="10" text-anchor="middle">{lbl}</text>')

    ends = []
    for idx, party in enumerate(order):
        pts = series.get(party, [])
        if not pts:
            continue
        color = CHART_COLORS[idx % len(CHART_COLORS)]
        coords = [(x(dates.index(item["date"])), y(item["value"])) for item in pts]
        ma = moving_average(pts)
        if len(ma) >= 2:
            ma_path = "M " + " L ".join(
                f"{x(dates.index(m['date'])):.1f},{y(m['value']):.1f}" for m in ma
            )
            parts.append(f'<path d="{ma_path}" fill="none" stroke="{color}" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/>')
        for item, (cx, cy) in zip(pts, coords):
            title = f"{party_label(party)} · {item.get('pollster','?')} · {item['date']} · {item['value']}%"
            parts.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="2.5" fill="{color}" opacity="0.8"><title>{title}</title></circle>')
        last = ma[-1] if ma else pts[-1]
        lx, ly = x(dates.index(last["date"])), y(last["value"])
        ends.append((ly, party, last["value"], color))

    for ly, party, value, color in sorted(ends):
        parts.append(f'<text x="{W-pad_r+8}" y="{ly+4:.1f}" fill="{color}" font-size="12.5" font-weight="700">{party_label(party)} {value:.1f}%</text>')
    parts.append(f'<text x="12" y="{pad_t+4}" fill="currentColor" opacity="0.55" font-size="10">% voto · media móvil 14 d</text>')
    parts.append("</svg>")
    return "".join(parts)

def build_prov_selector(escanos: dict, congreso: dict) -> list:
    import unicodedata

    def norm(s: str) -> str:
        s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
        return s.replace("/", " ").replace("-", " ").strip()

    c23 = {}
    for p in ((congreso.get("elecciones", {}) or {}).get("2023-07-23", {}) or {}).get("provincias", []) or []:
        c23[norm(p.get("nombre"))] = p
    out = []
    for e in escanos.get("provincias", []) or []:
        c = c23.get(norm(e.get("nombre")), {})
        esc = c.get("escanos", {}) or {}
        votos = c.get("votos", {}) or {}
        top = sorted(esc.items(), key=lambda kv: (-kv[1], -votos.get(kv[0], 0)))[:6]
        out.append({
            "nombre": e.get("nombre"),
            "escanos": e.get("escanos"),
            "electores": e.get("electores"),
            "electores_por_escanos": e.get("electores_por_escanos"),
            "participacion_2023": c.get("participacion"),
            "votantes_2023": c.get("votantes"),
            "escanos_2023": [{"partido": k, "escanos": v} for k, v in top],
        })
    return sorted(out, key=lambda x: x["nombre"])



def build_radar(latest: dict) -> dict:
    """Datos del radar visual: sondeos individuales, medias y trackings separados."""
    from collections import defaultdict

    parties = {p.get("party"): p for p in latest.get("parties", [])}
    fa_visible = _fa_aggregate_visible()
    means = {k: float((parties.get(k) or {}).get("mean") or 0) for k in ("PP", "PSOE", "VOX", "SUMAR") if fa_visible or k != "SUMAR"}
    trackers = {"ElectoPanel", "SW Demoscopia", "40dB tracking", "Sigma Dos tracking"}
    aliases = {"Celeste Tel": "Celeste-Tel", "IMOP Insights": "IMOP"}
    start = "2026-08-31"
    groups: dict = defaultdict(dict)
    hist = ROOT / "data" / "polls_history.csv"
    if hist.exists():
        with hist.open(encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                if (row.get("kind") or "tracking") == "average":
                    continue
                house = aliases.get((row.get("pollster") or "").strip(), (row.get("pollster") or "").strip())
                if house in trackers or not house or (row.get("date") or "") < start:
                    continue
                if row.get("party") not in ("PP", "PSOE", "VOX", "SUMAR"):
                    continue
                try:
                    groups[(row["date"], house)][row["party"]] = float(row["value"])
                except (TypeError, ValueError):
                    continue
    poll_meta: dict = {}
    if hist.exists():
        with hist.open(encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                if (row.get("kind") or "tracking") == "average":
                    continue
                house = aliases.get((row.get("pollster") or "").strip(), (row.get("pollster") or "").strip())
                if house in trackers or not house or (row.get("date") or "") < start:
                    continue
                if row.get("party") not in ("PP", "PSOE", "VOX", "SUMAR"):
                    continue
                key = (row["date"], house)
                meta = poll_meta.setdefault(key, {"url": "", "sample": "", "fieldwork_start": "", "fieldwork_end": ""})
                for src, dst in (("source_url", "url"), ("sample", "sample"), ("fieldwork_start", "fieldwork_start"), ("fieldwork_end", "fieldwork_end")):
                    if not meta.get(dst) and (row.get(src) or "").strip():
                        meta[dst] = (row.get(src) or "").strip()
    polls = []
    for (date, house), vals in groups.items():
        if all(p in vals for p in ("PP", "PSOE", "VOX", "SUMAR")):
            meta = poll_meta.get((date, house), {})
            polls.append({"house": house, "date": date, "pp": round(vals["PP"], 2),
                          "psoe": round(vals["PSOE"], 2), "vox": round(vals["VOX"], 2),
                          "sumar": round(vals["SUMAR"], 2),
                          "url": meta.get("url", ""), "sample": meta.get("sample", ""),
                          "fieldwork_start": meta.get("fieldwork_start", ""),
                          "fieldwork_end": meta.get("fieldwork_end", "")})
    polls.sort(key=lambda q: (q["date"], q["house"]))
    tracking_hist: dict = defaultdict(dict)
    if hist.exists():
        with hist.open(encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                house = aliases.get((row.get("pollster") or "").strip(), (row.get("pollster") or "").strip())
                if house not in trackers or (row.get("date") or "") < "2026-11-13":
                    continue
                if row.get("party") not in ("PP", "PSOE", "VOX", "SUMAR"):
                    continue
                try:
                    tracking_hist[house].setdefault(row["date"], {})[row["party"]] = float(row["value"])
                except (TypeError, ValueError):
                    continue
    tracking_series = []
    for house, by_date in tracking_hist.items():
        pts = []
        for d, vals in sorted(by_date.items()):
            if all(p in vals for p in ("PP", "PSOE", "VOX", "SUMAR")):
                pts.append({"date": d, "pp": round(vals["PP"], 2), "psoe": round(vals["PSOE"], 2),
                            "vox": round(vals["VOX"], 2), "sumar": round(vals["SUMAR"], 2),
                            "gap": round(vals["PP"] - vals["PSOE"], 2)})
        if pts:
            tracking_series.append({"house": house.replace(" tracking", ""), "points": pts,
                                    "last": pts[-1]["date"]})
    tracking_series.sort(key=lambda s: (-len(s["points"]), s["house"]))
    last = max((q["date"] for q in polls), default=latest.get("last_poll_date", ""))
    last_dt = datetime.strptime(last, "%Y-%m-%d") if last else datetime.now(TZ)
    window = (last_dt - timedelta(days=6)).strftime("%Y-%m-%d")
    today = datetime.now(TZ).strftime("%Y-%m-%d")
    month = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
    def label(d):
        try:
            return f"{int(d[8:10])} {month[int(d[5:7])-1]}"
        except Exception:
            return d
    ahead = sum(1 for q in polls if q["pp"] > q["psoe"])
    exceptions = len(polls) - ahead
    gap = latest.get("gap_pp_psoe")
    gap = float(gap) if gap is not None else means["PP"] - means["PSOE"]
    gap_sin = means["PP"] - means["PSOE"]
    try:
        gap_sin = float((parties.get("PP") or {}).get("mean_sin_cis_45d") or 0) - float((parties.get("PSOE") or {}).get("mean_sin_cis_45d") or 0)
    except Exception:
        pass
    def signed(n):
        return f"{'+' if n >= 0 else ''}{n:.1f}".replace(".", ",") + " pp"
    poll_dates = latest.get("poll_dates") or []
    win_dates = [q["date"] for q in polls if q["date"] >= window]
    first_win = label(min(win_dates)) if win_dates else label(window)
    last_win = label(max(win_dates)) if win_dates else label(last)
    health = latest.get("health") or {}
    hstatus = health.get("status", "warn")
    hlabel = {"ok": "Datos suficientes", "warn": "Datos frágiles", "bad": "Datos insuficientes"}.get(hstatus, "Datos frágiles")
    right = float(latest.get("bloc_right") or 0)
    blocks = []
    if fa_visible:
        left = float(latest.get("bloc_left") or 0)
        blocks = [
            {"label": "PP + VOX", "value": right, "note": "derecha"},
            {"label": "PSOE + Frente Amplio + Podemos", "value": left, "note": "izquierda"},
            {"label": "No asignado", "value": max(0.0, 100.0 - right - left), "note": "resto"},
        ]
    trackings = []
    for t in (latest.get("tracking_registry") or latest.get("tracking_latest") or []):
        try:
            trackings.append({**t, "display": str(t.get("pollster") or "").replace(" tracking", ""),
                              "date_label": label(t.get("date") or "")})
        except Exception:
            continue
    tracking_last = max((x.get("last") for x in tracking_series if x.get("last")), default=None)
    tracking_last_label = label(tracking_last) if tracking_last else "—"
    return {
        "polls": polls,
        "means": means,
        "start": start,
        "end": last,
        "window_start": window,
        "today": today,
        "election": "2026-11-29",
        "campaign_start": "2026-11-13",
        "campaign_end": "2026-11-27",
        "blackout_start": "2026-11-24",
        "blackout_end": "2026-11-28",
        "last_label": label(last),
        "today_label": label(today),
        "tracking_last": tracking_last,
        "tracking_last_label": tracking_last_label,
        "window_label": f"{first_win}–{last_win}",
        "n_polls": latest.get("n_polls", 0),
        "n_houses": health.get("n_pollsters", 0),
        "days_to_election": latest.get("days_to_election", 0),
        "days_since": health.get("days_since_last"),
        "blackout_label": "24–28 nov",
        "window_label": f"{first_win}–{last_win}",
        "health_label": hlabel,
        "gap_label": signed(gap),
        "gap_sin_cis_label": signed(gap_sin),
        "lede": f"{ahead} de {len(polls)} sondeos dan al PP por delante del PSOE. Las dos excepciones son barómetros del CIS, que publica estimación de voto y se sitúa en los extremos del rango." if exceptions == 2 else f"{ahead} de {len(polls)} sondeos dan al PP por delante del PSOE.",
        "blocks": blocks,
        "trackings": trackings,
        "tracking_series": tracking_series,
        "tracking_registry_n": latest.get("tracking_registry_n", len(trackings)),
        "tracking_no_ficha": latest.get("tracking_no_ficha", 0),
        "health": health,
        "data_cutoff": latest.get("updated_at", ""),
        "cis_recent": (json.loads(CIS_23N.read_text(encoding="utf-8")) if CIS_23N.exists() else None),
    }


def _party_display() -> dict:
    try:
        return json.loads(PARTY_DISPLAY_PATH.read_text(encoding="utf-8"))
    except Exception:
        return {}


def party_label(code: str) -> str:
    return _party_display().get(code, {}).get("display_name", code)


def _public_house_mean(house: dict, fa_visible: bool) -> dict:
    if fa_visible or not house:
        return house
    out = dict(house)
    out["parties"] = [p for p in house.get("parties", []) if p.get("party") != "SUMAR"]
    return out

def main(out: str = "web") -> None:
    global OUT
    OUT = out
    build_ts = datetime.now(TZ).strftime("%Y%m%d%H%M")
    build_date = datetime.now(TZ).strftime("%Y-%m-%d")
    version = "0.0.0"
    if os.path.exists("VERSION"):
        version = open("VERSION", encoding="utf-8").read().strip() or version
    try:
        import subprocess
        build_commit = subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"], text=True, stderr=subprocess.DEVNULL
        ).strip()
    except Exception:
        build_commit = "dev"
    now = datetime.now(TZ)
    if blackout.is_blackout(now):
        write_blackout_site(now, build_ts, build_date, version, build_commit)
        print(f"blackout activo · {now.date().isoformat()} · agregado y JSON retirados")
        return
    _remove_if_exists("data/blackout.json")
    ensure_dirs()
    _claves_og = ROOT / "gen" / "og-claves-29n.png"
    if _claves_og.exists():
        shutil.copyfile(_claves_og, os.path.join(OUT, "og-claves-29n.png"))
    write_css()
    write_js()
    write_robots()
    write_cambios()
    write_indexnow_key()
    write_llms()
    write_favicon()
    write_manifest(version)
    write_sw(build_ts)
    write_version_json(version, build_ts, build_date, build_commit)

    env = Environment(
        loader=FileSystemLoader("gen/templates"),
        autoescape=select_autoescape(["html", "xml"]),
    )

    escenarios = {}
    if os.path.exists("data/escenarios.json"):
        with open("data/escenarios.json", encoding="utf-8") as f:
            escenarios = json.load(f)
    congreso = {}
    if os.path.exists("data/congreso.json"):
        with open("data/congreso.json", encoding="utf-8") as f:
            congreso = json.load(f)
    meteo = {}
    if os.path.exists("data/meteo_electoral.json"):
        with open("data/meteo_electoral.json", encoding="utf-8") as f:
            meteo = json.load(f)

    m4 = {}
    if os.path.exists("data/cis_m4_2026.json"):
        with open("data/cis_m4_2026.json", encoding="utf-8") as f:
            m4 = json.load(f)

    cis3586 = {}
    if os.path.exists("data/cis_3586_2026.json"):
        with open("data/cis_3586_2026.json", encoding="utf-8") as f:
            cis3586 = json.load(f)

    m5 = {}
    if os.path.exists("data/m5_results.json"):
        with open("data/m5_results.json", encoding="utf-8") as f:
            m5 = json.load(f)
    prov_part = {}
    if os.path.exists("data/participacion_provincial.json"):
        with open("data/participacion_provincial.json", encoding="utf-8") as f:
            prov_part = json.load(f)

    p1 = {}
    if os.path.exists("data/p1_graficos.json"):
        with open("data/p1_graficos.json", encoding="utf-8") as f:
            p1 = json.load(f)
    resultados = {}
    if os.path.exists("data/resultados_29n.json"):
        with open("data/resultados_29n.json", encoding="utf-8") as f:
            resultados = json.load(f)
    snapshot = {}
    for candidate_path in (
        "data/pre_election_snapshot_closure.json",
        "data/pre_election_snapshot_working.json",
        "data/pre_election_snapshot.json",
    ):
        if os.path.exists(candidate_path):
            with open(candidate_path, encoding="utf-8") as f:
                snapshot = json.load(f)
            break
    calibration = build_calibration(resultados, snapshot)

    escanos = {"provincias": [], "total_escanos": 0}
    if os.path.exists("data/escanos_2026.json"):
        with open("data/escanos_2026.json", encoding="utf-8") as f:
            escanos = json.load(f)

    participacion = {"elecciones": []}
    if os.path.exists("data/participacion.json"):
        with open("data/participacion.json", encoding="utf-8") as f:
            participacion = json.load(f)
    els = participacion.get("elecciones", [])
    part_kpis = {
        "ultima": els[-1] if els else None,
        "media": round(sum(r["participacion"] for r in els) / len(els), 2) if els else None,
        "max": max(els, key=lambda r: r["participacion"]) if els else None,
        "min": min(els, key=lambda r: r["participacion"]) if els else None,
        "n": len(els),
    }

    censo = {}
    if os.path.exists("data/censo_2026.json"):
        with open("data/censo_2026.json", encoding="utf-8") as f:
            censo = json.load(f)

    lideres = {}
    if os.path.exists("data/cis_lideres_2026.json"):
        with open("data/cis_lideres_2026.json", encoding="utf-8") as f:
            lideres = json.load(f)

    oficial = circunscripciones.load()
    _of23 = oficial.get("elecciones", {}).get("2023-07-23", {})
    _prov23 = _of23.get("provincias", [])
    _cera_elect = sum(p.get("cera_electores", 0) for p in _prov23)
    _cera_vot = sum(p.get("cera_votantes", 0) for p in _prov23)
    _vot_total = sum(p.get("votantes", 0) for p in _prov23)
    cera_2023 = {
        "electores": _cera_elect,
        "votantes": _cera_vot,
        "votantes_totales": _vot_total,
        "participacion": round(100 * _cera_vot / _cera_elect, 2) if _cera_elect else None,
        "peso_votantes": round(100 * _cera_vot / _vot_total, 2) if _vot_total else None,
    }
    circ_pages = circunscripciones.build_pages(oficial, escanos, censo)
    competitive_provinces, competitive_summary = build_competitive_provinces(congreso, oficial, circ_pages)
    for p in circ_pages:
        p["jsonld"] = build_webpage_jsonld(
            f"{p['nombre']} · circunscripción 29N",
            f"/circunscripcion/{p['slug']}.html",
            f"{p['nombre']}: {p['escanos_2026']} {'diputado' if p['escanos_2026'] == 1 else 'diputados'}, censo y resultados oficiales de 2019 y 2023.",
        )
        dip = "diputado" if p["escanos_2026"] == 1 else "diputados"
        m23 = (p.get("marginales") or {}).get("2023-07-23") or {}
        ultimo = m23.get("ultimo") or {}
        siguiente = m23.get("siguiente") or {}
        margen = m23.get("margen_votos")
        if ultimo:
            cola = f"Último escaño: <strong>{ultimo.get('etiqueta')}</strong> con {fmt_miles(ultimo.get('votos') or 0)} votos."
            if siguiente and margen is not None:
                cola += f" La primera candidatura sin escaño era <strong>{siguiente.get('etiqueta')}</strong> y necesitaba {fmt_miles(margen)} votos más."
            else:
                cola += " No hay una candidatura sin escaño con opciones para calcular el margen."
        else:
            cola = "No hay escaños o candidaturas suficientes para calcular el margen de 2023."
        p["faq"] = [
            {"q": f"¿Cuántos diputados elige {p['nombre']} en el 29N?",
             "a": f"En el 29N, {p['nombre']} elige {p['escanos_2026']} {dip} al Congreso. Es la asignación legal del RD 806/2026; no es una proyección electoral."},
            {"q": f"¿Cuántos electores hay en {p['nombre']}?",
             "a": f"{fmt_miles(p['electores_2026'])} electores censados en 2026; {fmt_miles(p['electores_por_escanos'])} electores por escaño. Fuente: INE."},
            {"q": f"¿Qué pasó en {p['nombre']} en 2023?",
             "a": "Participación: " + (f"{fmt_pct(p['participacion_2023'])} %." if p.get("participacion_2023") is not None else "no consta.") + " " + cola.replace("<strong>", "").replace("</strong>", "")},
        ]
        p["faq_jsonld"] = json.dumps({
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "mainEntity": [
                {"@type": "Question", "name": f["q"], "acceptedAnswer": {"@type": "Answer", "text": f["a"]}}
                for f in p["faq"]
            ],
        }, ensure_ascii=False)

    latest = {"parties": []}
    if os.path.exists(os.path.join(OUT, "data/latest.json")):
        with open(os.path.join(OUT, "data/latest.json"), encoding="utf-8") as f:
            latest = json.load(f)
    cis_preelectoral = None
    if CIS_3584.exists():
        with open(CIS_3584, encoding="utf-8") as f:
            cis_preelectoral = json.load(f)

    now = datetime.now(TZ)
    today = now.strftime("%Y-%m-%d")

    campaign = now.replace(year=2026, month=11, day=13, hour=0, minute=0, second=0, microsecond=0)
    blackout_dt = now.replace(year=2026, month=11, day=24, hour=0, minute=0, second=0, microsecond=0)
    election_dt = now.replace(year=2026, month=11, day=29, hour=0, minute=0, second=0, microsecond=0)
    if now < campaign:
        phase, next_ms = "precampaña", "Campaña · 13 nov"
    elif now < blackout_dt:
        phase, next_ms = "campaña", "Blackout de sondeos · 24 nov"
    elif now < election_dt:
        phase, next_ms = "blackout", "Jornada electoral · 29 nov"
    else:
        phase, next_ms = "postelectoral", "—"
    calendar = [
        {"date": "6 oct", "label": "Convocatoria (BOE)", "state": "done"},
        {"date": "28 oct", "label": "Accidente ferroviario en Urda (Toledo): 69 fallecidos · contexto, no entra en la media", "state": "context",
         "source": "https://112.castillalamancha.es/112/comunicacion/el-gobierno-regional-informa-que-el-numero-de-personas-ingresadas-en-castilla-la"},
        {"date": "13–27 nov", "label": "Campaña electoral",
         "state": "done" if now >= blackout_dt else "active"},
        {"date": "19 nov", "label": "Debate electoral Sánchez-Feijóo · contexto, no entra en la media", "state": "context",
         "source": "https://www.rtve.es/noticias/20261118/pedro-sanchez-feijoo-debate-cara-elecciones-2026-horario-donde-ver/17315906.shtml"},
        {"date": "24–28 nov", "label": "Prohibición de sondeos",
         "state": "done" if now >= election_dt else ("active" if now >= blackout_dt else "")},
        {"date": "29 nov", "label": "Jornada electoral",
         "state": "active" if now >= election_dt else ""},
    ]
    in_blackout = blackout.is_blackout(now)
    fa_visible = _fa_aggregate_visible()
    parties_all = latest.get("parties", [])
    parties = [p for p in parties_all if fa_visible or p.get("party") != "SUMAR"]
    parties_table = [p for p in parties if not p.get("territorial")]
    parties_territorial = [p for p in parties if p.get("territorial")]
    parties_main = [p for p in parties if p.get("party") != "Otros" and not p.get("territorial")]
    for _p in parties_all + parties + parties_table + parties_territorial + parties_main:
        _p["party_label"] = party_label(_p.get("party") or "")
    series_all = latest.get("series", {}) or {}
    series = {k: v for k, v in series_all.items() if fa_visible or k != "SUMAR"}
    series_long_all = latest.get("series_long", {}) or {}
    series_long = {k: v for k, v in series_long_all.items() if fa_visible or k != "SUMAR"}
    if fa_visible and "SUMAR" in series_long:
        # La serie antigua de Sumar no se presenta como Frente Amplio.
        series_long["SUMAR"] = [p for p in series_long["SUMAR"] if p.get("date", "") >= "2026-10-12"]
    # Observaciones individuales de Frente Amplio: no hay agregado mientras
    # la etiqueta y la comparabilidad no estén cerradas.
    fa_audit = {}
    try:
        with open("data/auditoria_sondeos_20261117.csv", encoding="utf-8", newline="") as _af:
            for _r in csv.DictReader(_af):
                fa_audit[(_r.get("date"), _r.get("pollster"))] = _r
    except OSError:
        pass
    fa_observations = []
    for _p in series_all.get("SUMAR", []):
        _a = fa_audit.get((_p.get("date"), _p.get("pollster")), {})
        fa_observations.append({
            "date": _p.get("date"),
            "pollster": _p.get("pollster"),
            "value": _p.get("value"),
            "label_original": _a.get("label_original", "Frente Amplio"),
            "label_status": _a.get("label_status", "pendiente"),
            "source_url": _a.get("source_url"),
            "discrepancy": _a.get("discrepancy", ""),
            "note": _a.get("note", ""),
        })
    pp_row = next((p for p in parties if p.get("party") == "PP"), None)
    psoe_row = next((p for p in parties if p.get("party") == "PSOE"), None)
    gap_sin_cis = None
    if pp_row and psoe_row:
        pp_sin = pp_row.get("mean_sin_cis_45d")
        psoe_sin = psoe_row.get("mean_sin_cis_45d")
        if pp_sin is not None and psoe_sin is not None:
            gap_sin_cis = round(pp_sin - psoe_sin, 2)
    cis_comparison = []
    if cis_preelectoral:
        _cis = {r.get("party"): r for r in cis_preelectoral.get("vote_estimate", [])}
        _media = {p.get("party"): p for p in parties}
        for _party in ("PSOE", "PP", "VOX"):
            if _party in _cis and _party in _media:
                _cv = float(_cis[_party].get("pct") or 0)
                _mv = float(_media[_party].get("mean") or 0)
                cis_comparison.append({"party": _party, "cis": round(_cv, 2), "media": round(_mv, 2), "delta": round(_cv - _mv, 2)})

    build_ts = now.strftime("%Y%m%d%H%M")
    prov_selector = build_prov_selector(escanos, congreso)

    context = {
        "build_ts": build_ts,
        "build_date": build_date,
        "today": today,
        "version": version,
        "site_url": SITE_URL,
        "site_name": SITE_NAME,
        "site_title": SITE_TITLE,
        "site_desc": SITE_DESC,
        "updated_at": latest.get("updated_at", now.strftime("%Y-%m-%d %H:%M %Z")),
        "in_blackout": in_blackout,
        "blackout_reason": blackout.blackout_reason(),
        "parties": parties,
        "cis_preelectoral": cis_preelectoral,
        "cis_comparison": cis_comparison,
        "parties_table": parties_table,
        "parties_territorial": parties_territorial,
        "table_sum": round(sum(p["mean"] for p in parties_table), 2),
        "parties_main": parties_main,
        "fa_aggregate_visible": fa_visible,
        "fa_observations": fa_observations,
        "series": series,
        "hemicycle": build_hemicycle([
            x for x in latest.get("hemicycle", []) if fa_visible or x.get("party") != "SUMAR"
        ]),
        "poll_dates": latest.get("poll_dates", []),
        "n_polls": latest.get("n_polls", 0),
        "n_houses": (latest.get("health") or {}).get("n_pollsters", 0),
        "radar": build_radar(latest),
        "n_polls_sin_cis": latest.get("n_polls_sin_cis", 0),
        "n_polls_sin_cis_45d": latest.get("n_polls_sin_cis_45d", 0),
        "pp_mean": next((p["mean"] for p in parties if p["party"] == "PP"), None),
        "psoe_mean": next((p["mean"] for p in parties if p["party"] == "PSOE"), None),
        "sources": latest.get("sources", []),
        "chart_svg": build_chart(series_long, parties_main),
        "chart_legend": chart_legend(parties_main),
        "censo_jsonld": build_censo_jsonld(censo),
        "person_jsonld": build_person_jsonld(),
        "sparks_svg": build_sparklines(series_long, parties_main),
        "series_span": series_span(series_long),
        "updated_iso": latest.get("updated_at_iso", now.isoformat()),
        "low_n": latest.get("low_n", False),
        "window_span": latest.get("window_span", ""),
        "window_extended": latest.get("window_extended", False),
        "weight_basis": latest.get("weight_basis", ""),
        "phase": phase,
        "next_milestone": next_ms,
        "calendar": calendar,
        "censo": censo,
        "lideres": lideres,
        "lideres_29n": [x for x in (lideres.get("leaders") or []) if _party_display().get(x.get("party"), {}).get("display_in_29n_leaders", True)],
        "party_display": _party_display(),
        "party_label": party_label,
        "historical_party_label": lambda code: (_party_display().get(code, {}) or {}).get("historical_display_name", code),
        "age_svg": build_age_chart(censo.get("edad_sexo", [])),
        "cera_svg": build_cera_chart(censo.get("cera_paises", [])[:10]),
        "fmt_miles": fmt_miles,
        "fmt_pct": fmt_pct,
        "participacion": participacion,
        "part_chart": build_participacion_chart(participacion.get("elecciones", [])),
        "part_kpis": part_kpis,
        "health": latest.get("health", {}),
        "excluded_trackings": latest.get("excluded_trackings", []),
        "tracking_latest": latest.get("tracking_latest", []),
        "novedades": latest.get("novedades", []),
        "house_mean": _public_house_mean(latest.get("house_mean", {}), fa_visible),
        "weights": latest.get("weights") or {},
        "sensitivity": [
            {**s, "means": {k: v for k, v in (s.get("means") or {}).items() if k != "SUMAR"}}
            for s in latest.get("sensitivity", [])
        ] if not fa_visible else latest.get("sensitivity", []),
        "house_latest": latest.get("house_latest", []),
        "house_latest_sorted": sorted(latest.get("house_latest", []), key=lambda r: (r.get("pp") is None, -(r.get("pp") or 0))),
        "house_compare": build_house_compare(_public_house_mean(latest.get("house_mean", {}), fa_visible), parties),
        "escanos": escanos,
        "prov_selector": prov_selector,
        "prov_selector_json": json.dumps(prov_selector, ensure_ascii=False),
        "resultados": resultados,
        "p1": p1,
        "p1_part_svg": p1_charts.participation_svg(p1) if p1 else "",
        "p1_eff_svg": p1_charts.efficiency_svg(p1) if p1 else "",
        "p1_dev_svg": p1_charts.deviations_svg(p1) if p1 else "",
        "graficos_jsonld": build_webpage_jsonld("Gráficos del 29N", "/graficos.html", "Participación, eficiencia del voto y robustez de la media. Sin microdatos ni pronóstico."),
        "resultados_svg": build_hemicycle_svg([{"party": p, "seats": n} for p, n in (resultados.get("diputados") or {}).items()]) if (resultados.get("diputados") or {}) else "",

        "resultados_colors": {p: HEMI_PARTY_COLORS.get(p, HEMI_PARTY_COLORS["Otros"]) for p in ((resultados.get("diputados") or {}).keys())},        "congreso": congreso,
        "prov_part": prov_part,
        "m5": m5,
        "m4": m4,
        "cis3586": cis3586,
        "part_jsonld": build_participacion_jsonld(),
        "territorio_jsonld": build_territorio_jsonld(),
        "circ_pages": circ_pages,
        "circ_count": len(circ_pages),
        "competitive_provinces": competitive_provinces,
        "competitive_summary": competitive_summary,
        "calibration": calibration,
        "fuente_congreso": oficial.get("meta", {}),
        "changelog": novedades.parse("CHANGELOG.md"),
        "circ_index_jsonld": build_webpage_jsonld(
            "Las 52 circunscripciones",
            "/circunscripciones.html",
            "Fichas de las 52 circunscripciones con escaños, censo, resultados de 2019 y 2023 y calculadora D'Hondt.",
        ),
        "factores_jsonld": build_factores_jsonld(),
        "m4_jsonld": build_m4_jsonld(),
        "noche_jsonld": build_webpage_jsonld("Noche electoral 29N", "/noche-electoral.html", "Qué se publica, cuándo y con qué fuente."),
        "claves_jsonld": build_webpage_jsonld("Claves del 29N", "/claves.html", "Datos para leer el 29N sin pronóstico: voto exterior, electores nuevos, voto sin escaño, edad y estructura del sistema (electores por escaño y márgenes)."),
        "webpages": {
            "lideres.html": build_webpage_jsonld("Valoración de líderes", "/lideres.html", "Valoración 1–10 de cuatro líderes según el CIS de octubre de 2026. Una sola casa y una sola ola."),
            "candidatos.html": build_webpage_jsonld("Candidatos y cabezas de lista", "/candidatos.html", "Cabezas de lista proclamados BOE/JEC y menciones en titulares, 24 h y 7 días. No es intención de voto."),
            "dirigentes.html": build_webpage_jsonld("Dirigentes y candidatos", "/dirigentes.html", "Registro operativo con estado verificado/pendiente, ID único y menciones en prensa. No publica cargos no contrastados."),
            "metodologia.html": build_webpage_jsonld("Metodología", "/metodologia.html", "Método de sondeos, censo, participación, territorio y M5."),
            "fuentes.html": build_webpage_jsonld("Fuentes y datos abiertos", "/fuentes.html", "Fuentes, catálogo de datos y licencias."),
            "caveat.html": build_webpage_jsonld("Qué no dice este sitio", "/caveat.html", "Límites y no-objetivos del observatorio."),
            "glosario.html": build_webpage_jsonld("Glosario", "/glosario.html", "Diccionario breve de términos electorales y de sondeos."),
            "radar.html": build_webpage_jsonld("Radar visual de sondeos", "/radar.html", "Nube de sondeos, brecha PP-PSOE y bloques de voto. Media de sondeos publicados, no pronóstico."),
            "robustez.html": build_webpage_jsonld("Robustez del dato", "/robustez.html", "Cinco indicadores de la base de la media: sondeos, casas, antigüedad, muestra e IQR."),
            "hemiciclo.html": build_webpage_jsonld("Simulación nacional de escaños (distrito único)", "/hemiciclo.html", "Simulación mecánica con D'Hondt de distrito único por fecha de sondeo. No es una proyección ni la composición real del Congreso; excluye territoriales."),
            "como-leer.html": build_webpage_jsonld("Cómo leer la media", "/como-leer.html", "Guía breve para leer una media de sondeos sin sobreinterpretar."),
            "apoyo.html": build_webpage_jsonld("Apoyar el proyecto", "/apoyo.html", "Ko-fi, compartir y colaboración."),
            "privacidad.html": build_webpage_jsonld("Privacidad", "/privacidad.html", "Datos del aviso por correo, finalidad, conservación y derechos. Sin cookies ni perfilado."),
            "about.html": build_webpage_jsonld("Acerca del proyecto", "/about.html", "Proyecto local-first, estático y sin tracking."),
            "en.html": build_webpage_jsonld("Spain 29N polls", "/en.html", "Aggregated average of published polls with range, sources and limits. Not a forecast."),
            "en/method.html": build_webpage_jsonld("Method", "/en/method.html", "How the average, weights and limits are built."),
            "en/hemicycle.html": build_webpage_jsonld("Hemicycle", "/en/hemicycle.html", "Mechanical national D'Hondt simulation. Not a projection."),
            "en/robustness.html": build_webpage_jsonld("Robustness", "/en/robustness.html", "Sample, dispersion, source and house weights."),
            "en/limits.html": build_webpage_jsonld("Limits and glossary", "/en/limits.html", "What the observatory does not say."),
            "en/data.html": build_webpage_jsonld("Data", "/en/data.html", "Open JSON, versioned data and reproducibility."),
            "en/competitive.html": build_webpage_jsonld("Competitive provinces", "/en/competitive.html", "2023 official margin between the top two parties. Factual context, not a projection."),
            "en/majorities.html": build_webpage_jsonld("Majority calculator", "/en/majorities.html", "Arithmetic sum of simulated seats with a 176 threshold. Not a pact or investiture forecast."),
            "en/post-election.html": build_webpage_jsonld("Post-election calibration", "/en/post-election.html", "Pre-election average versus official results, errors and seats."),
            "competitivas.html": build_webpage_jsonld("Provincias competitivas", "/competitivas.html", "Provincias ordenadas por el margen oficial de 2023 entre los dos primeros. Contexto factual, no proyección."),
            "gobernabilidad.html": build_webpage_jsonld("Gobernabilidad y árbitros territoriales", "/gobernabilidad.html", "Aritmética de investidura sobre el Congreso oficial de 2023: 176 escaños, partidos territoriales y escenarios. No es una proyección."),
            "escenarios.html": build_webpage_jsonld("Escenarios de escaños", "/escenarios.html", "Escenario provincial con swing uniforme desde 2023, D'Hondt y rangos p10-p90. No es un pronóstico ni una probabilidad electoral."),
            "mayorias.html": build_webpage_jsonld("Calculadora de mayorías", "/mayorias.html", "Suma aritmética de escaños simulados con umbral 176. No predice pactos ni investidura."),
            "postelectoral.html": build_webpage_jsonld("Calibración post-electoral", "/postelectoral.html", "Comparación entre la última media pre-electoral y el escrutinio oficial."),
            "contexto-cis-3586.html": build_cis3586_jsonld(),
            "incrustar.html": build_webpage_jsonld("Incrustar los datos del 29N", "/incrustar.html", "Guía de uso de los embeds de media, robustez y hemiciclo, con atribución y límites."),
            "aviso.html": build_webpage_jsonld("Avisos del 29N", "/aviso.html", "Aviso por correo solo cuando cambie la media o el hemiciclo. Doble opt-in y baja en un clic."),
            "prensa.html": build_webpage_jsonld("Kit de prensa", "/prensa.html", "Titular canónico, cifras, método, cita y contacto para medios."),
        },
        "meteo_rows": build_meteo_rows(meteo),
        "congreso_2023": congreso.get("elecciones", {}).get("2023-07-23", {}),
        "cera_2023": cera_2023,
        "resultados_2023_rows": build_resultados_2023(
            congreso.get("elecciones", {}).get("2023-07-23", {}).get("nacional", {})
        ),
        "prov_2023": (prov_part.get("elecciones", {}).get("2023-07-23", {}).get("provincias", [])),
        "escanos_chart": build_escanos_chart(escanos.get("provincias", [])),
        "escanos_gap_chart": build_escanos_gap_chart(escanos.get("provincias", [])),
        "estructura_claves": build_claves_estructura(circ_pages, censo, escanos),
        "escanos_kpis": {
            "total": escanos.get("total_escanos", 0),
            "n": len(escanos.get("provincias", [])),
            "media": round(sum(p["electores"] for p in escanos.get("provincias", [])) / max(1, escanos.get("total_escanos", 1)), 0),
            "min": min(escanos.get("provincias", []), key=lambda p: p["electores_por_escanos"]) if escanos.get("provincias") else None,
            "max": max(escanos.get("provincias", []), key=lambda p: p["electores_por_escanos"]) if escanos.get("provincias") else None,
            "low80": sum(p["escanos"] for p in escanos.get("provincias", []) if p["electores_por_escanos"] < 80000),
            "low80_pct": round(100 * sum(p["escanos"] for p in escanos.get("provincias", []) if p["electores_por_escanos"] < 80000) / max(1, escanos.get("total_escanos", 1)), 1),
        },
        "days_to_election": latest.get("days_to_election", 0),
        "days_to_blackout": latest.get("days_to_blackout", 0),
        "last_poll_date": latest.get("last_poll_date"),
        "gap_pp_psoe": latest.get("gap_pp_psoe"),
        "gap_pp_psoe_sin_cis": gap_sin_cis,
        "bloc_right": latest.get("bloc_right"),
        "bloc_left": None if not fa_visible else latest.get("bloc_left"),
        "sim_congress": simulate_congress(parties_main),
        "gobernabilidad": build_gobernabilidad(congreso),
        "escenarios": escenarios,
        "escenarios_charts": build_escenarios_charts(escenarios),
        "mayorias_sim": {
            "label": "Última foto",
            "n_polls": latest.get("n_polls", 0),
            "reserved": 28,
            "seats": [{"party": k, "seats": v} for k, v in simulate_congress(parties_main, total=322).items()],
        },
        "ref_congreso": REF_CONGRESO,
        "jsonld": build_jsonld(parties, latest.get("updated_at", today)),
        "indexnow_key": INDEXNOW_KEY,
        "share_url": SITE_URL + "/",
    }

    for tname in ["claves.html", "index.html", "radar.html", "graficos.html", "hemiciclo.html", "metodologia.html", "fuentes.html", "about.html", "caveat.html", "electorado.html", "lideres.html", "participacion.html", "territorio.html",
             "circunscripciones.html", "mi-circunscripcion.html", "como-leer.html", "robustez.html", "glosario.html", "novedades.html", "apoyo.html", "sobre-mi.html", "privacidad.html", "noche-electoral.html", "factores.html", "comportamiento.html", "contexto-cis-3586.html", "competitivas.html", "gobernabilidad.html", "escenarios.html", "mayorias.html", "postelectoral.html", "candidatos.html", "dirigentes.html", "incrustar.html", "aviso.html", "prensa.html", "en.html", "en/method.html", "en/hemicycle.html", "en/robustness.html", "en/limits.html", "en/data.html", "en/competitive.html", "en/majorities.html", "en/post-election.html"]:
        tpl = env.get_template(tname + ".j2")
        html = tpl.render(current=tname, **context)
        with open(os.path.join(OUT, tname), "w", encoding="utf-8") as f:
            f.write(html)

    for embed_name in ("medias", "robustez", "hemiciclo"):
        tpl_embed = env.get_template(f"embed/{embed_name}.html.j2")
        html = tpl_embed.render(current=f"embed/{embed_name}.html", **context)
        with open(os.path.join(OUT, "embed", f"{embed_name}.html"), "w", encoding="utf-8") as f:
            f.write(html)

    tpl_circ = env.get_template("circunscripcion.html.j2")
    for p in circ_pages:
        html = tpl_circ.render(current="circunscripciones.html", circ=p, **context)
        with open(os.path.join(OUT, "circunscripcion", p["slug"] + ".html"), "w", encoding="utf-8") as f:
            f.write(html)

    write_sitemap(today, [f"circunscripcion/{p['slug']}.html" for p in circ_pages] + ["cis-3584-indecisos.html", "voto-provincial.html"])
    write_censo_data(censo)
    write_participacion_data(participacion)
    write_escanos_data(escanos)
    write_gobernabilidad_data(context.get("gobernabilidad"))
    if escenarios:
        with open(os.path.join(OUT, "data", "escenarios.json"), "w", encoding="utf-8") as f:
            json.dump(escenarios, f, ensure_ascii=False, indent=2)
    write_congreso_oficial_data(oficial)
    write_municipios_data(circ_pages, censo)
    write_auditoria_data()
    write_trackings_data(latest)
    write_robustez_data(latest)
    write_cis_3584_data(cis_preelectoral)
    write_resultados_data(resultados)
    if os.path.exists("data/p1_graficos.json"):
        shutil.copyfile("data/p1_graficos.json", os.path.join(OUT, "data", "p1_graficos.json"))
    write_congreso_web(prov_part, congreso)
    write_m5_data(m5)
    write_m4_data(m4)
    write_cis3586_data(cis3586)
    write_meteo_data(meteo)
    write_repro_data(version, build_ts, build_date, build_commit, latest)
    append_snapshot_rss()

    public_latest = {
        **latest,
        "parties": [p for p in latest.get("parties", []) if fa_visible or p.get("party") != "SUMAR"],
        "series": {k: v for k, v in (latest.get("series") or {}).items() if fa_visible or k != "SUMAR"},
        "series_long": {k: v for k, v in (latest.get("series_long") or {}).items() if fa_visible or k != "SUMAR"},
        "hemicycle": [x for x in latest.get("hemicycle", []) if fa_visible or x.get("party") != "SUMAR"],
        "house_mean": _public_house_mean(latest.get("house_mean", {}), fa_visible),
        "sensitivity": [
            {**s, "means": {k: v for k, v in (s.get("means") or {}).items() if fa_visible or k != "SUMAR"}}
            for s in latest.get("sensitivity", [])
        ],
        "bloc_left": latest.get("bloc_left") if fa_visible else None,
        "fa_aggregate_visible": fa_visible,
        "fa_observations": fa_observations,
        "n_houses": (latest.get("health") or {}).get("n_pollsters", 0),
        "n_pollsters": (latest.get("health") or {}).get("n_pollsters", 0),
    }
    os.makedirs(os.path.join(OUT, "data"), exist_ok=True)
    with open(os.path.join(OUT, "data", "latest.json"), "w", encoding="utf-8") as f:
        json.dump(public_latest, f, ensure_ascii=False, indent=2)

    if datetime(2026, 11, 1).date() <= now.date() < datetime(2026, 11, 29).date():
        os.makedirs("data", exist_ok=True)
        if write_pre_election_snapshot(latest, now):
            print("foto pre-electoral congelada", PRE_SNAPSHOT_FINAL)

    print("build ok", now)


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="web")
    a = ap.parse_args()
    main(a.out)
