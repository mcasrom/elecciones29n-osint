#!/usr/bin/env python3
"""Audita las olas de sondeos/trackings del 29N sin cambiar la media pública."""
from __future__ import annotations
import csv, json, collections
from pathlib import Path

ROOT=Path('/home/deploy/elecciones29n-osint')
DATA=ROOT/'data'
rows=list(csv.DictReader((DATA/'polls_history.csv').open(encoding='utf-8')))
registry=list(csv.DictReader((DATA/'trackings_registry.csv').open(encoding='utf-8')))

def reg_for(pollster,date):
    for r in registry:
        if (r.get('pollster') or '')==pollster and (r.get('date') or '')==date:
            return r
    return {}

waves={}
for r in rows:
    if (r.get('kind') or '').lower()=='average':
        continue
    key=((r.get('pollster') or '').strip(),(r.get('date') or '').strip())
    w=waves.setdefault(key,{
        'pollster':key[0],'date':key[1],'kind':(r.get('kind') or '').strip(),
        'parties':0,'source_url':r.get('source_url') or '',
        'sample':None,'method':None,'poll_type':None,'fieldwork_status':None,
        'fieldwork_start':None,'fieldwork_end':None,'in_average':None,
    })
    w['parties']+=1
    for f in ('sample','method','poll_type','fieldwork_status','fieldwork_start','fieldwork_end','in_average','source_url'):
        if not w.get(f) and (r.get(f) or '').strip():
            w[f]=r[f].strip()

for w in waves.values():
    reg=reg_for(w['pollster'],w['date'])
    if reg:
        w['sample']=w['sample'] or reg.get('sample') or None
        w['method']=w['method'] or reg.get('method') or None
        w['registry_status']=reg.get('status') or ''
    w['has_sample']=bool(w.get('sample'))
    w['has_method']=bool(w.get('method'))
    w['has_fieldwork']=bool(w.get('fieldwork_start') or w.get('fieldwork_end'))
    w['included_in_average']=str(w.get('in_average') or '').lower()=='true'
    if w['kind']=='standard' and w['has_sample'] and w['has_method'] and w['included_in_average']:
        w['audit_status']='verificado_en_media'
    elif w['has_sample'] and w['has_method']:
        w['audit_status']='ficha_parcial'
    else:
        w['audit_status']='sin_muestra_o_metodo'

ordered=sorted(waves.values(),key=lambda x:(x['date'],x['pollster']))
out={
    'generated_at':'2026-12-02',
    'source':'data/polls_history.csv + data/trackings_registry.csv',
    'note':'Auditoría read-only. No recalcula la media pública. Clasifica según los campos existentes; no reasigna kind sin fuente.',
    'summary':{
        'waves':len(ordered),
        'kind':dict(collections.Counter(w['kind'] for w in ordered)),
        'pollsters':len(set(w['pollster'] for w in ordered)),
        'with_sample':sum(w['has_sample'] for w in ordered),
        'with_method':sum(w['has_method'] for w in ordered),
        'included_in_average':sum(w['included_in_average'] for w in ordered),
        'audit_status':dict(collections.Counter(w['audit_status'] for w in ordered)),
        'last_date':max(w['date'] for w in ordered),
    },
    'waves':ordered,
}
(DATA/'poll_waves_audit.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(out['summary'],ensure_ascii=False,indent=2))
print('last 10:')
for w in ordered[-10:]:
    print(w['date'],w['pollster'],w['kind'],'sample='+str(w['sample']),'method='+str(w['method']),'avg='+str(w['included_in_average']),w['audit_status'])
