#!/usr/bin/env python3
"""Add clearance-checked ground stitching to the review board, then refill.
Always run native DRC after this script. Uses the completion router's obstacle map.
"""
import json,math
import pcbnew as p
from complete_routes import obstacles,grid,mm,HERE
b=p.LoadBoard(str(HERE/'motor-board.kicad_pcb'));nets=b.GetNetsByName();removed=[]
report=json.loads((HERE/'reports/drc.json').read_text())
removeids={it['uuid'] for v in report['violations'] if v['type'] in ('holes_co_located','via_dangling') for it in v['items'] if it['description'].startswith('Via')}
for t in list(b.GetTracks()):
 if t.m_Uuid.AsString() in removeids:b.Remove(t);removed.append(t)
p.ZONE_FILLER(b).Fill(b.Zones())
blocked,vb=obstacles(b,'GND',.6)
holes=[(p.ToMM(x.GetPosition().x),p.ToMM(x.GetPosition().y)) for f in b.GetFootprints() for x in f.Pads() if x.GetDrillSize().x>0]
holes += [(p.ToMM(t.GetPosition().x),p.ToMM(t.GetPosition().y)) for t in b.GetTracks() if t.Type()==p.PCB_VIA_T]
zones=list(b.Zones());added=[]
for x in range(23,158,3):
 for y in range(23,93,3):
  ix,iy=grid(x,y)
  if vb[iy,ix] or blocked[:,iy,ix].any():continue
  if any(math.hypot(x-a,y-c)<1.4 for a,c in holes):continue
  pos=p.VECTOR2I(mm(x),mm(y))
  if not all(z.GetFilledPolysList(z.GetLayer()).Contains(pos) for z in zones):continue
  v=p.PCB_VIA(b);v.SetPosition(pos);v.SetWidth(mm(.6));v.SetDrill(mm(.3));v.SetNet(nets['GND']);b.Add(v);added.append([x,y]);holes.append((x,y))
p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(HERE/'motor-board.kicad_pcb'),b)
(HERE/'reports/ground-stitching.json').write_text(json.dumps({'added':added,'removed_redundant_vias':len(removed)},indent=2))
print('Added',len(added),'ground stitches; removed',len(removed),'redundant vias')
