#!/usr/bin/env python3
"""Tarjeta 1200x630 para el post de gráficos del 29N."""
from __future__ import annotations
import argparse, json, os
from PIL import Image, ImageDraw, ImageFont

BG=(15,16,38); PANEL=(24,26,54); FG=(238,240,246); MUTED=(167,171,196); ACCENT=(255,90,31); BLUE=(142,197,255); RED=(190,18,60); OK=(61,220,151); LINE=(48,52,88)

def font(size, bold=False, serif=False):
    c=[]
    if serif: c += ["/usr/share/fonts/truetype/noto/NotoSerif-Bold.ttf","/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"]
    if bold: c += ["/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf","/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf","/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
    else: c += ["/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf","/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf","/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
    for p in c:
        if os.path.exists(p): return ImageFont.truetype(p,size)
    return ImageFont.load_default()

def fmt(v, dec=2): return ('%.*f' % (dec,v)).replace('.',',')

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--data',default='data/p1_graficos.json'); ap.add_argument('--out',default='web/og-graficos.png'); a=ap.parse_args()
    d=json.load(open(a.data,encoding='utf-8')); part=d['participacion']; eff={r['party']:r for r in d['eficiencia']}; rob=d['robustez']
    img=Image.new('RGB',(1200,630),BG); dr=ImageDraw.Draw(img)
    dr.rectangle([0,0,1200,10],fill=ACCENT)
    dr.text((54,36),'elecciones29n-osint',font=font(28,True),fill=FG)
    dr.text((54,76),'Gráficos · elecciones generales 29N 2026',font=font(21),fill=MUTED)
    dr.text((54,132),'El 29N en tres gráficos',font=font(62,True,serif=True),fill=FG)
    dr.rectangle([56,207,210,212],fill=ACCENT)
    dr.text((54,230),'Participación, eficiencia del voto y robustez de la media.',font=font(24),fill=MUTED)
    tiles=[(fmt(part['2026_final'])+' %','participación provisional'),(f"{eff['PP']['votes_per_seat_2026']:,.0f}".replace(',','.')+'','votos por escaño · PP'),(fmt(rob['kish_effective_polls'])+'','Kish · sondeos efectivos')]
    x=54; y=306; w=338; h=150
    for i,(val,label) in enumerate(tiles):
        xx=x+i*(w+18)
        dr.rounded_rectangle([xx,y,xx+w,y+h],radius=14,fill=PANEL,outline=LINE,width=1)
        dr.text((xx+18,y+22),val,font=font(46,True),fill=ACCENT if i==0 else FG)
        dr.text((xx+18,y+94),label,font=font(18),fill=MUTED)
    dr.text((54,502),'Tres cortes de participación · votos por escaño 2023 vs 2026 · 30 sondeos y 17 casas.',font=font(20),fill=MUTED)
    dr.rounded_rectangle([54,548,1146,598],radius=25,fill=(16,58,46),outline=OK,width=2)
    dr.text((78,558),'Sin microdatos: no hay edad × partido ni Sankey individual.',font=font(22,True),fill=OK)
    dr.text((54,602),'elecciones29n.pruebapublica.com/graficos.html · provisional 99,99 %',font=font(16),fill=MUTED)
    img.save(a.out,'PNG',optimize=True); print('ok',a.out,img.size)
if __name__=='__main__': main()
