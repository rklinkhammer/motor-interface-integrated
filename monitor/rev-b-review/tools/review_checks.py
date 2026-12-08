"""Mechanical, connector pin-map and nominal shared-slot fit checks."""
from pathlib import Path
import json,math,hashlib,csv
import pcbnew as p
R=Path(__file__).resolve().parents[1];b=p.LoadBoard(str(R/'monitor-board.kicad_pcb'));a=p.LoadBoard(str(R.parent/'monitor-board.kicad_pcb'));fs={f.GetReference():f for f in b.GetFootprints()};old={f.GetReference():f for f in a.GetFootprints()};mm=p.ToMM
assert b.GetCopperLayerCount()==2
edge=next(d for d in b.GetDrawings() if d.GetLayer()==p.Edge_Cuts);assert (mm(edge.GetStart().x),mm(edge.GetStart().y),mm(edge.GetEnd().x),mm(edge.GetEnd().y))==(20,20,120,103)
assert set(fs)==set(old)
for r,f in fs.items():
 assert {q.GetNumber():q.GetNetname() for q in f.Pads()}=={q.GetNumber():q.GetNetname() for q in old[r].Pads()},r
for r in ('H1','H2','U1'):
 assert fs[r].GetPosition()==old[r].GetPosition() and fs[r].GetOrientationDegrees()==old[r].GetOrientationDegrees(),r
for r in ('H1','H2','H3','H4'):assert mm(next(iter(fs[r].Pads())).GetDrillSize().x)==4.3
for r in ('H3','H4'):
 assert fs[r].GetPosition().x==old[r].GetPosition().x and fs[r].GetPosition().y-old[r].GetPosition().y==p.FromMM(8)
for a,c in [('J3','J4'),('J5','J6')]:assert fs[a].GetPosition().x==fs[c].GetPosition().x
assert fs['J7'].GetOrientationDegrees()==90
assert fs['J9'].GetFPID().GetUniStringLibId()=='Review_Connectors:Header_JSTXH_1x02_Shared'
for r in ('J1','J7','J9','J10','J11'):
 for g in fs[r].GraphicalItems():
  if g.GetLayer()==p.F_CrtYd:
   bb=g.GetBoundingBox();assert mm(bb.GetBottom())<103,r
report={'outline_mm':[100,83],'unchanged':'Circuit, all component pin-net mappings, ESP32 module placement, top M4 mounting-hole positions','connectors':{},'sources':['https://www.jst-mfg.com/product/pdf/eng/eXH.pdf'],'limitations':['Shared slots are custom, not the JST standard round-hole land pattern. Verify finished plated-slot dimensions with the fabricator and perform physical fit checks with both intended connectors before production.','Existing electrical and firmware qualification items remain in the Rev A documentation.']}
for r in ('J3','J4','J5','J6','J7','J9'):
 f=fs[r];pads=sorted(f.Pads(),key=lambda q:int(q.GetNumber()));n=len(pads);delta=(n-1)*.02;worst=0
 for i,q in enumerate(pads):
  assert abs(mm(q.GetFPRelativePosition().x))<1e-6 and abs(mm(q.GetFPRelativePosition().y)-i*2.54)<1e-6
  assert q.GetDrillShape()==p.PAD_DRILL_SHAPE_OBLONG
  sx,sy=mm(q.GetDrillSize().x),mm(q.GetDrillSize().y);radius=sx/2;end=(sy-sx)/2
  # Nominal 0.64mm square pin corners inside the obround for either array.
  for offset in (0,delta-i*.04):
   for dy in (-.32,.32):
    distance=math.hypot(.32,max(abs(offset+dy)-end,0));assert distance<radius
    worst=max(worst,distance)
 report['connectors'][r]={'pins':n,'header_pitch_mm':2.54,'JST_pitch_mm':2.5,'JST_array_center_offset_mm':delta,'finished_slot_nominal_mm':[sx,sy],'nominal_radial_fit_margin_mm':round(radius-worst,4),'mating_header':f'B{n}B-XH-A (no locating boss)','mating_housing':f'XHP-{n}','unchanged_pinout':{q.GetNumber():q.GetNetname() for q in pads}}
(R/'reports/review-checks.json').write_text(json.dumps(report,indent=2)+'\n');print('PASS: 100x83, unchanged circuit/pinouts/module; aligned connectors and shifted bottom holes, shared-slot nominal fit.')
with (R/'bom-review.csv').open('w') as out:
 w=csv.writer(out);w.writerow(['Reference','Value','Footprint','Assembly note'])
 for r,f in sorted(fs.items()):
  note='Populate either 0.1-inch male header or JST-XH vertical header; not both' if r in report['connectors'] else ''
  w.writerow([r,f.GetValue(),f.GetFPID().GetUniStringLibId(),note])
