#!/usr/bin/env python3
"""Auditoría interna 29N: media preelectoral, resultado provisional y CIS.
No publica conclusiones; genera datos para las piezas del cierre 29N."""
from __future__ import annotations
import json
from pathlib import Path

ROOT=Path('/home/deploy/elecciones29n-osint')
latest=json.loads((ROOT/'web/data/latest.json').read_text())
result=json.loads((ROOT/'data/resultados_29n.json').read_text())
cis3584=json.loads((ROOT/'data/cis_3584_2026.json').read_text())
cis3587=json.loads((ROOT/'data/cis_20261123.json').read_text())
mean={p['party']: float(p['mean']) for p in latest.get('parties',[]) if p.get('mean') is not None}
pct={k: round(float(v),2) for k, v in result.get('pct',{}).items()} if isinstance(result.get('pct'),dict) else {}
# result pct is added separately; fallback map from result votes not available
map_result={'PP':'PP','PSOE':'PSOE','VOX':'VOX','SUMAR':'FA','ERC':'ERC','SAF':'SAF'}
rows=[]
for party,poll_mean in mean.items():
    rparty=map_result.get(party,party)
    if rparty not in pct: continue
    rows.append({'party':party,'result_party':rparty,'poll_mean':round(poll_mean,2),'result_pct':pct[rparty],
                 'error_result_minus_poll':round(pct[rparty]-poll_mean,2)})
cis_rows=[]
for label,data in [('3584',cis3584),('3587',cis3587)]:
    if label == '3587':
        items = [{'party': k, 'pct': data[k]} for k in ('pp','psoe','vox','sumar') if data.get(k) is not None]
    else:
        items = data.get('vote_estimate',[])
    for item in items:
        rparty={'pp':'PP','psoe':'PSOE','vox':'VOX','sumar':'FA','SUMAR':'FA','Frente Amplio':'FA','ERC-Podemos':'ERC','EH-Bildu':'EH Bildu','Compromís: Front Valencià':'Compromís-EUPV-Podem-ERPV',
                'Adelante Andalucía':'Adelante Andalucía','Podemos':'PODEMOS','EAJ-PNV':'EAJ-PNV','BNG':'BNG','Junts':'Junts','SALF':'SALF'}.get(item['party'],item['party'])
        if rparty in pct:
            cis_rows.append({'study':label,'party':item['party'],'result_party':rparty,'cis_pct':float(item['pct']),
                             'result_pct':pct[rparty],'error_result_minus_cis':round(pct[rparty]-float(item['pct']),2)})
house=[]
for h in latest.get('house_latest',[]):
    if h.get('pp') is None or h.get('psoe') is None: continue
    house.append({'pollster':h.get('pollster'),'date':h.get('date'),'pp':h.get('pp'),'psoe':h.get('psoe'),
                  'pp_error':round(pct.get('PP',0)-h['pp'],2),'psoe_error':round(pct.get('PSOE',0)-h['psoe'],2)})
out={
 'status':'provisional',
 'note':'Resultado provisional 99,99%; conclusiones definitivas tras escrutinio general 4-7 dic.',
 'source':result.get('meta',{}),
 'average':{'n_polls':latest.get('n_polls'),'n_houses':(latest.get('health') or {}).get('n_pollsters'),'last_poll_date':latest.get('last_poll_date'),'window_days':latest.get('window_days'),'rows':rows},
 'cis':cis_rows,
 'house_latest':house,
 'limits':['Resultado provisional; puede cambiar.','La media y el CIS usan modelos y fechas distintas; no son equivalentes.','La comparación es descriptiva; no prueba intención ni coordinación.'],
}
(ROOT/'data/analysis_29n_audit.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(out,ensure_ascii=False,indent=2))
