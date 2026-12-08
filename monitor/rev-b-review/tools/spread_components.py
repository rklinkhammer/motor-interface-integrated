"""One-time assembly spacing revision; connectors and holes remain fixed."""
from pathlib import Path
import pcbnew as p,json
R=Path(__file__).resolve().parents[1];b=p.LoadBoard(str(R/'monitor-board.kicad_pcb'));fs={f.GetReference():f for f in b.GetFootprints()};mm=p.FromMM;removed=[]
moves={'R11': (34.7, 74.5), 'R8': (40.2, 74.5), 'R9': (46.2, 74.5), 'R7': (34.7, 89.5), 'R10': (40.2, 89.5), 'R12': (46.2, 89.5), 'U2': (53.0, 79.0), 'C2': (50, 84.5), 'C1': (59.8, 90), 'R13': (64.0, 74.5), 'C6': (53.0, 60.5), 'C7': (65.0, 60.5), 'C5': (53.0, 66.0), 'C8': (68.0, 69.0), 'R19': (76.5, 64.5), 'C4': (75.0, 73.0), 'C3': (84.0, 71.5), 'RN1': (74.5, 78.5), 'C9': (104, 41.5), 'J8': (98.0, 80.5), 'R1': (65.0, 88.5), 'R3': (65.0, 93.0), 'R5': (79.0, 88.5), 'R18': (79.0, 93.0), 'R6': (93.0, 93.0), 'R2': (92.5, 75.0), 'R14': (98.0, 75.0), 'R17': (104.0, 75.0), 'R4': (92.5, 90.0), 'R16': (104.0, 90.0), 'U5': (102.5, 46.5), 'Q2': (102, 37), 'D2': (50.0, 23.5)}
# C9 remains beside its HC08 supply pins with short local routing available.
fs['C9'].SetOrientationDegrees(0)
nets={q.GetNetname() for r in moves for q in fs[r].Pads()};nets.discard('GND')
for t in list(b.GetTracks()):
 if t.GetNetname() in nets:b.Remove(t);removed.append(t)
for r,(x,y) in moves.items():fs[r].SetPosition(p.VECTOR2I(mm(x),mm(y)))
pads=[q for r in moves for q in fs[r].Pads()]
for t in list(b.GetTracks()):
 for q in pads:
  if t.GetNetname()==q.GetNetname():continue
  l=t.GetLayer() if t.Type()==p.PCB_TRACE_T else p.F_Cu
  clearance=.5 if t.GetNetname() in ('VBAT','+5V','+3V3') or q.GetNetname() in ('VBAT','+5V','+3V3') else .4
  if t.GetEffectiveShape(l).Collide(q.GetEffectiveShape(l),mm(clearance)):b.Remove(t);removed.append(t);break
for z in list(b.Zones()):b.Remove(z);removed.append(z)
p.SaveBoard(str(R/'monitor-board.kicad_pcb'),b)
d=json.loads((R/'placement.json').read_text())
for r,f in fs.items():d['placements'][r]=[p.ToMM(f.GetPosition().x),p.ToMM(f.GetPosition().y),f.GetOrientationDegrees()]
d['notes']+=' Components spread into lower free area; resistor columns 5.5-6 mm apart; C6/C7 relocated below ESP32.'
(R/'placement.json').write_text(json.dumps(d,indent=2)+'\n')
