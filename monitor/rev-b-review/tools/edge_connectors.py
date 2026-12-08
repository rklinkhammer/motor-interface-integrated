"""One-time bottom-edge connector revision from the aligned layout."""
from pathlib import Path
import pcbnew as p,json,re
R=Path(__file__).resolve().parents[1];mm=p.FromMM
# Generate just the two-pin shared pattern using the established construction.
s=(R/'tools/dual_headers.py').read_text().split("b=p.LoadBoard")[0].replace('for count in (6,10):','for count in (2,):')
exec(compile(s,str(R/'tools/dual_headers.py'),'exec'))
b=p.LoadBoard(str(R/'monitor-board.kicad_pcb'));fs={f.GetReference():f for f in b.GetFootprints()};removed=[]
old=fs['J9'];name='Header_JSTXH_1x02_Shared';f=p.FootprintLoad(str(R/'Review_Connectors.pretty'),name);f.SetFPID(p.LIB_ID('Review_Connectors',name));f.SetReference('J9');f.SetValue(old.GetValue());f.SetPath(old.GetPath())
nets={q.GetNumber():q.GetNetname() for q in old.Pads()}
for q in f.Pads():q.SetNet(b.GetNetsByName()[nets[q.GetNumber()]])
b.Remove(old);removed.append(old);b.Add(f);fs['J9']=f
moves={'J1':(48,96.3,180),'J7':(84.5,98.6,90),'J10':(57,98.3,0),'J11':(71,98.3,0),'J9':(103.5,98.6,90)}
nets={q.GetNetname() for r in moves for q in fs[r].Pads()};nets.discard('GND')
for t in list(b.GetTracks()):
 if t.GetNetname() in nets:b.Remove(t);removed.append(t)
for r,(x,y,a) in moves.items():fs[r].SetOrientationDegrees(a);fs[r].SetPosition(p.VECTOR2I(mm(x),mm(y)))
# Remove retained tracks that collide with relocated pads before autorouting.
pads=[q for r in moves for q in fs[r].Pads()]
for t in list(b.GetTracks()):
 for q in pads:
  if t.GetNetname()==q.GetNetname():continue
  l=t.GetLayer() if t.Type()==p.PCB_TRACE_T else p.F_Cu
  clearance=.5 if t.GetNetname() in ('VBAT','+5V','+3V3') or q.GetNetname() in ('VBAT','+5V','+3V3') else .4
  if t.GetEffectiveShape(l).Collide(q.GetEffectiveShape(l),mm(clearance)):
   b.Remove(t);removed.append(t);break
for z in list(b.Zones()):b.Remove(z);removed.append(z)
p.SaveBoard(str(R/'monitor-board.kicad_pcb'),b)
d=json.loads((R/'placement.json').read_text())
for r,(x,y,a) in moves.items():d['placements'][r]=[x,y,a]
d['notes']+=' Bottom connectors moved toward edge; J7 rotated 180 degrees; J9 shared JST-XH/header.'
(R/'placement.json').write_text(json.dumps(d,indent=2)+'\n')
path=R/'monitor-board.kicad_sch';s=path.read_text();start=s.index('(property "Reference" "J9"');end=s.index('(property "Datasheet"',start);part=s[start:end];part=re.sub(r'(\(property "Footprint" ")[^"]+',r'\g<1>Review_Connectors:Header_JSTXH_1x02_Shared',part);s=s[:start]+part+s[end:];path.write_text(s)
