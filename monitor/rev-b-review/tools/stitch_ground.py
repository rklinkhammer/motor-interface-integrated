"""Connect filled ground islands with a minimal set of clearance-checked vias."""
from pathlib import Path
import math,json
import pcbnew as p
from shapely.geometry import Polygon,Point
from shapely.strtree import STRtree
R=Path(__file__).resolve().parents[1];b=p.LoadBoard(str(R/'monitor-board.kicad_pcb'));polys=[];layers=[]
def coords(chain):return [(p.ToMM(chain.CPoint(i).x),p.ToMM(chain.CPoint(i).y)) for i in range(chain.PointCount())]
for z in b.Zones():
 if z.GetNetname()!='GND':continue
 s=z.GetFilledPolysList(z.GetLayer())
 for i in range(s.OutlineCount()):
  g=Polygon(coords(s.COutline(i)),[coords(s.CHole(i,j)) for j in range(s.HoleCount(i))]).buffer(0)
  if not g.is_empty:polys.append(g);layers.append(z.GetLayer())
tree=STRtree(polys);parent=list(range(len(polys)))
def find(i):
 while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
 return i
def union(ids):
 if ids:
  root=find(ids[0])
  for i in ids[1:]:parent[find(i)]=root
pads=[q for f in b.GetFootprints() for q in f.Pads()]
for q in pads+[t for t in b.GetTracks() if t.Type()==p.PCB_VIA_T]:
 if q.GetNetname()!='GND':continue
 x,y=p.ToMM(q.GetPosition().x),p.ToMM(q.GetPosition().y)
 if isinstance(q,p.PAD):sx,sy=p.ToMM(q.GetSize().x),p.ToMM(q.GetSize().y)
 else:sx=sy=p.ToMM(q.GetWidth(p.F_Cu))
 ids=set()
 for i in range(32):
  point=Point(x+.45*sx*math.cos(i*math.pi/16),y+.45*sy*math.sin(i*math.pi/16));ids.update(int(j) for j in tree.query(point,predicate='intersects'))
 union(list(ids))
before=len({find(i) for i in parent});added=[]
obstacles=[t for t in b.GetTracks() if t.GetNetname()!='GND']+[q for q in pads if q.GetNetname()!='GND'];holes=[(q.GetPosition(),max(q.GetDrillSize().x,q.GetDrillSize().y)/2) for q in pads if q.GetDrillSize().x>0]
for step in (.5,.25,.1):
 if len({find(i) for i in parent})<=1:break
 for yi in range(int(21/step),int(102/step)):
  for xi in range(int(21/step),int(119/step)):
   x,y=xi*step,yi*step;ids=[int(i) for i in tree.query(Point(x,y),predicate='intersects')]
   if len({layers[i] for i in ids})<2 or len({find(i) for i in ids})<2:continue
   pos=p.VECTOR2I(p.FromMM(x),p.FromMM(y));v=p.PCB_VIA(b);v.SetPosition(pos);v.SetWidth(p.FromMM(.6));v.SetDrill(p.FromMM(.3));v.SetNet(b.GetNetsByName()['GND'])
   if any(math.hypot(pos.x-q.x,pos.y-q.y)<rad+p.FromMM(.4) for q,rad in holes):continue
   shape=v.GetEffectiveShape(p.F_Cu)
   if any(shape.Collide(o.GetEffectiveShape(o.GetLayer() if o.Type()==p.PCB_TRACE_T else p.F_Cu),p.FromMM(.5 if o.GetNetname() in ('VBAT','+5V','+3V3') else .4)) for o in obstacles):continue
   b.Add(v);union(ids);added.append([x,y]);holes.append((pos,p.FromMM(.15)))
   if len({find(i) for i in parent})<=1:break
  if len({find(i) for i in parent})<=1:break
p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(R/'monitor-board.kicad_pcb'),b);report={'initial_ground_components_estimate':before,'remaining_components_estimate':len({find(i) for i in parent}),'added_vias_mm':added,'via_diameter_mm':.6,'drill_mm':.3,'note':'Native DRC is authoritative for final connectivity.'};(R/'reports/ground-stitching.json').write_text(json.dumps(report,indent=2)+'\n');print(report)
