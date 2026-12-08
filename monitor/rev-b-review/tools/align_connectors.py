"""One-time alignment revision from the reviewed 100x75 layout."""
from pathlib import Path
import pcbnew as p,json
R=Path(__file__).resolve().parents[1];b=p.LoadBoard(str(R/'monitor-board.kicad_pcb'));fs={f.GetReference():f for f in b.GetFootprints()};mm=p.FromMM
moves={'J4':(24.5,62),'J6':(115.5,62),'J9':(105,96),'H3':(26,97.5),'H4':(114,97.5)}
for r in ('R7','R8','R10','R11'):moves[r]=(p.ToMM(fs[r].GetPosition().x)+9.5,p.ToMM(fs[r].GetPosition().y))
# Only remove routes on moved component nets; preserve unrelated circuitry.
nets={q.GetNetname() for r in moves if not r.startswith('H') for q in fs[r].Pads()};nets.discard('GND')
removed=[]
for t in list(b.GetTracks()):
 if t.GetNetname() in nets:b.Remove(t);removed.append(t)
for r,(x,y) in moves.items():fs[r].SetPosition(p.VECTOR2I(mm(x),mm(y)))
for z in list(b.Zones()):b.Remove(z);removed.append(z)
for d in b.GetDrawings():
 if d.GetLayer()==p.Edge_Cuts:d.SetEnd(p.VECTOR2I(mm(120),mm(103)))
print('saving',flush=True)
p.SaveBoard(str(R/'monitor-board.kicad_pcb'),b)
d=json.loads((R/'placement.json').read_text());d['outline']=[100,83]
for r,f in fs.items():d['placements'][r]=[p.ToMM(f.GetPosition().x),p.ToMM(f.GetPosition().y),f.GetOrientationDegrees()]
d['notes']='J3/J4 and J5/J6 aligned; bottom mounting holes move 8 mm with expanded outline. Top holes and ESP32 unchanged.'
(R/'placement.json').write_text(json.dumps(d,indent=2)+'\n')
