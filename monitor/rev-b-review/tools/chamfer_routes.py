"""Replace clear 90-degree track corners with two 45-degree bends.
Preserves endpoints, pads, vias, branches, and the existing minimum width.
Native DRC/refill is mandatory afterward.
"""
from pathlib import Path
from collections import defaultdict
import math,json
import pcbnew as p
R=Path(__file__).resolve().parents[1];b=p.LoadBoard(str(R/'monitor-board.kicad_pcb'));xy=lambda v:(v.x,v.y);vec=lambda v:p.VECTOR2I(*v);power={'VBAT','+5V','+3V3'}
nodes=defaultdict(list);fixed=set();changes=[]
for t in b.GetTracks():
 if t.Type()==p.PCB_TRACE_T:
  for q in (t.GetStart(),t.GetEnd()):nodes[(t.GetNetCode(),t.GetLayer(),xy(q))].append(t)
 else:
  for layer in (p.F_Cu,p.B_Cu):fixed.add((t.GetNetCode(),layer,xy(t.GetPosition())))
pads=[q for f in b.GetFootprints() for q in f.Pads()]
for key,adj in nodes.items():
 net,layer,node=key
 if len(adj)!=2 or key in fixed or any(t.IsLocked() for t in adj):continue
 if any(q.GetNetCode()==net and q.IsOnLayer(layer) and q.GetEffectiveShape(layer).Collide(vec(node),0) for q in pads):continue
 a,c=adj
 # Revalidate endpoints because a neighboring corner may already be changed.
 if any(t.GetStart()!=vec(node) and t.GetEnd()!=vec(node) for t in adj):continue
 ends=[xy(t.GetEnd()) if t.GetStart()==vec(node) else xy(t.GetStart()) for t in adj]
 dirs=[(q[0]-node[0],q[1]-node[1]) for q in ends];lens=[math.hypot(*d) for d in dirs]
 if min(lens)<p.FromMM(.9) or abs(sum(x*y for x,y in zip(*dirs)))>1000:continue
 cut=min(p.FromMM(.5),min(lens)/3);points=[tuple(round(node[i]+cut*d[i]/length) for i in (0,1)) for d,length in zip(dirs,lens)]
 t=p.PCB_TRACK(b);t.SetStart(vec(points[0]));t.SetEnd(vec(points[1]));t.SetWidth(min(a.GetWidth(),c.GetWidth()));t.SetLayer(layer);t.SetNet(a.GetNet());shape=t.GetEffectiveShape(layer)
 if any(shape.Collide(o.GetEffectiveShape(layer),p.FromMM(.5 if a.GetNetname() in power or o.GetNetname() in power else .4)-1) for o in list(b.GetTracks())+pads if o.GetNetCode()!=net and o.IsOnLayer(layer)):continue
 for old,q in zip(adj,points):
  if old.GetStart()==vec(node):old.SetStart(vec(q))
  else:old.SetEnd(vec(q))
 b.Add(t);changes.append({'net':a.GetNetname(),'corner_mm':[p.ToMM(v) for v in node]})
p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(R/'monitor-board.kicad_pcb'),b);(R/'reports/corner-cleanup.json').write_text(json.dumps(changes,indent=2)+'\n');print('Chamfered',len(changes),'clear right-angle corners')
