#!/usr/bin/env python3
"""Simplify same-width unbranched chains to straight/45-degree routes.
Preserves locked copper and junctions; checks new copper against native item
shapes with >=0.4/0.5 mm clearance. Refill and native DRC required afterward.
"""
import json
from pathlib import Path
from collections import defaultdict
import pcbnew as p
ROOT=Path(__file__).resolve().parents[1]
board=ROOT/'motor-board.kicad_pcb'
b=p.LoadBoard(str(board));removed=[];changes=[]
xy=lambda q:(q.x,q.y)
vec=lambda q:p.VECTOR2I(*q)
uid=lambda t:t.m_Uuid.AsString()
power={'VIN_RAW','BUS12','OUT1','OUT2','VM'}

def paths(a,z):
 dx=z[0]-a[0];dy=z[1]-a[1]
 if dx==0 or dy==0 or abs(dx)==abs(dy):return [[a,z]]
 d=min(abs(dx),abs(dy));sx=1 if dx>0 else -1;sy=1 if dy>0 else -1
 return [[a,(a[0]+sx*d,a[1]+sy*d),z],[a,(z[0]-sx*d,z[1]-sy*d),z]]

def length(points):
 return sum(((c[0]-a[0])**2+(c[1]-a[1])**2)**.5 for a,c in zip(points,points[1:]))

for iteration in range(8):
 tracks=[t for t in b.GetTracks() if t.Type()==p.PCB_TRACE_T]
 groups=defaultdict(list);nodes=defaultdict(list);fixed=set()
 for t in tracks:
  for q in (t.GetStart(),t.GetEnd()):nodes[(t.GetNetCode(),t.GetLayer(),xy(q))].append(t)
  if not t.IsLocked():groups[(t.GetNetCode(),t.GetLayer(),t.GetWidth())].append(t)
 for f in b.GetFootprints():
  for pad in f.Pads():
   for layer in (p.F_Cu,p.B_Cu):
    if pad.IsOnLayer(layer):fixed.add((pad.GetNetCode(),layer,xy(pad.GetPosition())))
 for t in b.GetTracks():
  if t.Type()==p.PCB_VIA_T:
   for layer in (p.F_Cu,p.B_Cu):fixed.add((t.GetNetCode(),layer,xy(t.GetPosition())))
 seen=set();chains=[]
 for (net,layer,width),ts in groups.items():
  def stops(q):
   adj=nodes[(net,layer,q)]
   return (net,layer,q) in fixed or len(adj)!=2 or any(t.IsLocked() or t.GetWidth()!=width for t in adj)
  for seed in ts:
   if uid(seed) in seen:continue
   ends=[xy(seed.GetStart()),xy(seed.GetEnd())]
   if not any(stops(q) for q in ends):continue
   start=next(q for q in ends if stops(q));pts=[start];chain=[];t=seed
   while True:
    if uid(t) in seen:break
    seen.add(uid(t));chain.append(t)
    q=xy(t.GetEnd()) if xy(t.GetStart())==pts[-1] else xy(t.GetStart());pts.append(q)
    if stops(q):break
    t=next(c for c in nodes[(net,layer,q)] if uid(c)!=uid(t))
   if len(chain)>1:chains.append((chain,pts))
 for chain,pts in chains:
  seed=chain[0];layer=seed.GetLayer();net=seed.GetNetname();width=seed.GetWidth()
  candidates=[(lo,hi,path) for size in range(len(chain),1,-1) for lo in range(len(chain)-size+1) for hi in [lo+size] for path in paths(pts[lo],pts[hi])];obstacles=[]
  for item in list(b.GetTracks())+[q for f in b.GetFootprints() for q in f.Pads()]:
   if item.GetNetCode()==seed.GetNetCode() or not item.IsOnLayer(layer):continue
   obstacles.append((item.GetEffectiveShape(layer),p.FromMM(.5 if net in power or item.GetNetname() in power else .4)))
  for lo,hi,path in candidates:
   oldpts=pts[lo:hi+1];oldchain=chain[lo:hi]
   if len(path)>=len(oldpts) or length(path)>length(oldpts)+1:continue
   new=[];valid=True
   for a,c in zip(path,path[1:]):
    t=p.PCB_TRACK(b);t.SetStart(vec(a));t.SetEnd(vec(c));t.SetLayer(layer);t.SetWidth(width);t.SetNet(seed.GetNet())
    shape=t.GetEffectiveShape(layer)
    # Remain inside original 100 x 83 outline with 0.5mm copper-edge margin.
    margin=p.FromMM(.5)+width/2
    if any(not(p.FromMM(20)+margin<=q[0]<=p.FromMM(120)-margin and p.FromMM(20)+margin<=q[1]<=p.FromMM(103)-margin) for q in (a,c)):valid=False;break
    if any(shape.Collide(s,clearance-1) for s,clearance in obstacles):valid=False;break
    new.append(t)
   if not valid:continue
   for t in oldchain:b.Remove(t);removed.append(t)
   for t in new:b.Add(t)
   changes.append({'net':net,'layer':b.GetLayerName(layer),'old_segments':len(oldchain),'new_segments':len(new),'old_length_mm':round(length(oldpts)/1e6,4),'new_length_mm':round(length(path)/1e6,4)})
   break
p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(board),b)
(ROOT/'reports/route-cleanup.json').write_text(json.dumps({'changes':changes,'segments_removed':sum(c['old_segments']-c['new_segments'] for c in changes),'length_removed_mm':round(sum(c['old_length_mm']-c['new_length_mm'] for c in changes),4)},indent=2)+'\n')
print(len(changes),'chains simplified;',sum(c['old_segments']-c['new_segments'] for c in changes),'segments removed')
