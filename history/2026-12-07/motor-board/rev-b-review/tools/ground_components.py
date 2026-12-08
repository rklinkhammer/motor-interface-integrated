#!/usr/bin/env python3
"""Find ground copper components and request shortest pad-to-pad repairs.
Writes route requests separately from native DRC evidence; recheck after routing.
"""
import json,math
import pcbnew as p
from shapely.geometry import Polygon,Point,LineString,box
from shapely.ops import unary_union
from pathlib import Path
H=Path(__file__).resolve().parents[1];b=p.LoadBoard(str(H/'motor-board.kicad_pcb'))
def xy(v):return p.ToMM(v.x),p.ToMM(v.y)
def points(o):return [xy(o.CPoint(i)) for i in range(o.PointCount())]
shapes=[[],[]];pads=[];vias=[]
for z in b.Zones():
 if z.GetNetname()!='GND':continue
 l=0 if z.GetLayer()==p.F_Cu else 1;q=z.GetFilledPolysList(z.GetLayer())
 for i in range(q.OutlineCount()):shapes[l].append(Polygon(points(q.Outline(i)),[points(q.Hole(i,j)) for j in range(q.HoleCount(i))]).buffer(0))
for f in b.GetFootprints():
 for pad in f.Pads():
  if pad.GetNetname()!='GND':continue
  pos=xy(pad.GetPosition());bb=pad.GetBoundingBox()
  geom=Point(pos).buffer(p.ToMM(pad.GetSize().x)/2) if pad.GetShape()==p.PAD_SHAPE_CIRCLE else box(p.ToMM(bb.GetLeft()),p.ToMM(bb.GetTop()),p.ToMM(bb.GetRight()),p.ToMM(bb.GetBottom()))
  for l,layer in enumerate([p.F_Cu,p.B_Cu]):
   if pad.IsOnLayer(layer):shapes[l].append(geom)
  pads.append((pad,pos,f.GetReference()+'.'+pad.GetNumber()))
for t in b.GetTracks():
 if t.GetNetname()!='GND':continue
 if t.Type()==p.PCB_VIA_T:
  pos=xy(t.GetPosition());vias.append((t,pos,'via'));g=Point(pos).buffer(p.ToMM(t.GetWidth(p.F_Cu))/2)
  shapes[0].append(g);shapes[1].append(g)
 else:shapes[0 if t.GetLayer()==p.F_Cu else 1].append(LineString([xy(t.GetStart()),xy(t.GetEnd())]).buffer(p.ToMM(t.GetWidth())/2))
polys=[]
for layer in shapes:
 u=unary_union(layer);polys.append(list(u.geoms) if u.geom_type=='MultiPolygon' else [u])
parent={ (l,i):(l,i) for l in range(2) for i in range(len(polys[l]))}
def root(a):
 while parent[a]!=a:parent[a]=parent[parent[a]];a=parent[a]
 return a
def join(a,c):parent[root(c)]=root(a)
def hit(pos,l):
 point=Point(pos)
 return next(((l,i) for i,g in enumerate(polys[l]) if g.covers(point)),None)
for item,pos,name in pads+vias:
 a,c=hit(pos,0),hit(pos,1)
 if a is not None and c is not None:join(a,c)
groups={}
for item,pos,name in pads+vias:
 a=hit(pos,0) or hit(pos,1)
 if a is not None:groups.setdefault(root(a),[]).append((item,pos,name))
print('Ground groups:',[(len(v),[x[2] for x in v if x[2]!='via']) for v in groups.values()])
requests=[];groups=list(groups.values());groups.sort(key=len,reverse=True)
while len(groups)>1:
 main=groups[0];other=groups.pop();ap=[x for x in main if x[2]!='via'];cp=[x for x in other if x[2]!='via']
 if not cp:
  print('Via-only island:',[x[1] for x in other]);continue
 a,c=min(((a,c) for a in ap for c in cp),key=lambda ac:math.dist(ac[0][1],ac[1][1]))
 requests.append({'items':[{'uuid':item.m_Uuid.AsString(),'pos':{'x':pos[0],'y':pos[1]}} for item,pos,name in (a,c)]});main.extend(other)
(H/'reports/ground-route-requests.json').write_text(json.dumps({'unconnected_items':requests},indent=2))
