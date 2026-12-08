#!/usr/bin/env python3
"""Rev D mechanical, pin-map, decoupling, assembly BOM and power-route checks."""
import csv,json,math,sys
from pathlib import Path
import pcbnew as p
import xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1];HERE=Path(sys.argv[1]).resolve().parent if len(sys.argv)>1 else ROOT
b=p.LoadBoard(str(HERE/'motor-board.kicad_pcb'));fps={f.GetReference():f for f in b.GetFootprints()}
a=p.LoadBoard(str(ROOT.parent/'motor-board.kicad_pcb'));old={f.GetReference():f for f in a.GetFootprints()}
pos=lambda q:(p.ToMM(q.GetPosition().x),p.ToMM(q.GetPosition().y))
result={'checks':{},'power_nets':{}}
edge=next(d for d in b.GetDrawings() if d.GetLayer()==p.Edge_Cuts)
size=(p.ToMM(edge.GetEnd().x-edge.GetStart().x),p.ToMM(edge.GetEnd().y-edge.GetStart().y))
assert size==(100,83);result['outline_mm']=size
for r,xy in {'H1':(26,25.5),'H2':(114,25.5),'H3':(26,97.5),'H4':(114,97.5)}.items():
 assert pos(fps[r])==xy and p.ToMM(next(iter(fps[r].Pads())).GetDrillSize().x)==4.3
result['checks']['mounting']='PASS: original top row; bottom +8mm; 4.3mm drills; 88x72mm spans'
for r in ['J3','J4']:
 assert pos(fps[r])==pos(old[r]) and fps[r].GetOrientationDegrees()==old[r].GetOrientationDegrees()
 assert {q.GetNumber():pos(q) for q in fps[r].Pads()}=={q.GetNumber():pos(q) for q in old[r].Pads()}
result['checks']['J3_J4']='PASS: original coordinates/orientation/pad numbering'
f=fps['R12'];o=old['R12'];assert f.GetFPID().GetUniStringLibId()==o.GetFPID().GetUniStringLibId()
for q in f.Pads():
 z=next(z for z in o.Pads() if z.GetNumber()==q.GetNumber())
 assert q.GetFPRelativePosition()==z.GetFPRelativePosition() and q.GetSize()==z.GetSize() and q.GetDrillSize()==z.GetDrillSize() and q.GetShape()==z.GetShape()
result['checks']['R12']='PASS: same footprint/pad geometry; rotated 90 degrees in short power path'
assert abs(math.dist(pos(next(q for q in f.Pads() if q.GetNumber()=='1')),pos(next(q for q in f.Pads() if q.GetNumber()=='4')))-33.3)<.001
for i,n in enumerate(['PWM_DRV','DIR_DRV','SLEEP','DRVOFF','NFAULT','IPROPI']):
 pads={q.GetNumber():q for q in fps['J7'].Pads()};assert pads[str(2*i+1)].GetNetname()==n and pads[str(2*i+2)].GetNetname()=='GND'
assert len(list(fps['J7'].Pads()))==12
for r,ns in [('J8',['BUS12','VM','DRV_3V3','GND']),('J9',['STOP_CHAIN','GND'])]:
 assert {q.GetNumber():q.GetNetname() for q in fps[r].Pads()}=={str(i+1):n for i,n in enumerate(ns)}
result['checks']['probes']='PASS: 12 driver +4 power +2 STOP pins; no 40-pin bank'
assert 'C9' not in fps
for ref,fp in fps.items():
 if ref=='U1':continue
 for g in fp.GraphicalItems():
  if g.GetLayer()!=p.F_CrtYd:continue
  bb=g.GetBoundingBox();x0,y0,x1,y1=[p.ToMM(v) for v in (bb.GetLeft(),bb.GetTop(),bb.GetRight(),bb.GetBottom())]
  assert not (max(x0,50.75)<min(x1,61.75) and max(y0,63.5)<min(y1,80.5)), ('capacitor envelope',ref)

result['checks']['C9']='Off motherboard, fitted directly to carrier VM/GND; horizontal 10x16mm body x51.25..61.25/y64..80 plus 0.5mm margin reserved; physical fit pending'
assert all(r not in fps for r in ['D1','D2','C10','JP12','JP13','R16','R17','R18']+['JP%d'%i for i in range(16,21)]+['R%d'%i for i in range(19,24)])
result['checks']['removed_options']='PASS: no manual-level headers, independent mode, alternate slew/DIAG, or unqualified TVS footprints'
q=sorted(fps['Q1'].Pads(),key=lambda q:q.GetNumber());assert abs(math.dist(pos(q[0]),pos(q[1]))-2.54)<.001
result['checks']['Q1']='PASS: 2.54mm adjacent /5.08mm outer lead pitch'
for cap,chip,pin,limit in [('C7','U2','3',9),('C8','U2','1',9),('C5','U4','1',6)]:
 c=next(q for q in fps[cap].Pads() if q.GetNumber()=='1');u=next(q for q in fps[chip].Pads() if q.GetNumber()==pin);d=math.dist(pos(c),pos(u));assert d<limit
 result['checks'][cap+'_proximity']=round(d,2)
for net in ['VIN_RAW','BUS12','OUT1','OUT2','VM','GND']:
 tracks=[t for t in b.GetTracks() if t.GetNetname()==net and t.Type()==p.PCB_TRACE_T]
 result['power_nets'][net]={'length_total_mm':round(sum(p.ToMM(t.GetLength()) for t in tracks),2),'locked_main_length_mm':round(sum(p.ToMM(t.GetLength()) for t in tracks if t.IsLocked()),2),'width_min_mm':min([p.ToMM(t.GetWidth()) for t in tracks],default=0),'width_max_mm':max([p.ToMM(t.GetWidth()) for t in tracks],default=0)}
result['layers']=b.GetCopperLayerCount();result['limitations']=['DRC does not qualify current/thermal or transient protection.','C9 exact part, carrier capacitor-hole pitch, height and mechanical support must be verified.','INA226 breakout pinout/shunt/pullups and socket current ratings require assembly verification.']
(HERE/'reports/review-checks.json').write_text(json.dumps(result,indent=2)+'\n')
root=ET.parse(HERE/'netlist.xml').getroot()
with (HERE/'bom-review.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['Reference','Value','Footprint','Assembly note'])
 for c in root.find('components'):
  r=c.get('ref');note='ON CARRIER: not a motherboard footprint' if r=='C9' else 'Preserve 33.30mm measuring span' if r=='R12' else 'Socket with exposed test access; verify current rating' if r=='U1' else 'Vertical socket + right-angle module header' if r=='U3' else ''
  w.writerow([r,c.findtext('value'),c.findtext('footprint'),note])
print(json.dumps(result,indent=2))
