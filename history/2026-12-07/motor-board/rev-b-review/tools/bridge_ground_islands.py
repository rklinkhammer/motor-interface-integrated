#!/usr/bin/env python3
"""Place only vias that bridge distinct GND components across layers."""
from ground_components import *
from complete_routes import obstacles,grid,mm
import numpy as np
from shapely.strtree import STRtree
blocked,vb=obstacles(b,'GND',.6);trees=[STRtree(q) for q in polys]
holes=[xy(pad.GetPosition()) for f in b.GetFootprints() for pad in f.Pads() if pad.GetDrillSize().x]+[xy(t.GetPosition()) for t in b.GetTracks() if t.Type()==p.PCB_VIA_T]
nets=b.GetNetsByName();added=[]
for x in np.arange(21,159,.25):
 for y in np.arange(21,94,.25):
  ix,iy=grid(x,y)
  if vb[iy,ix] or blocked[:,iy,ix].any():continue
  point=Point(x,y);nodes=[]
  for l in [0,1]:
   ids=trees[l].query(point,predicate='intersects');nodes.append((l,int(ids[0])) if len(ids) else None)
  a,c=nodes
  if a is None or c is None or root(a)==root(c):continue
  if any(math.hypot(x-hx,y-hy)<1.3 for hx,hy in holes):continue
  v=p.PCB_VIA(b);v.SetPosition(p.VECTOR2I(mm(float(x)),mm(float(y))));v.SetWidth(mm(.6));v.SetDrill(mm(.3));v.SetNet(nets['GND']);b.Add(v)
  join(a,c);holes.append((x,y));added.append((float(x),float(y)))
p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(H/'motor-board.kicad_pcb'),b)
print('Bridged ground islands with vias:',added)
(H/'reports/ground-bridges.json').write_text(json.dumps(added,indent=2))
