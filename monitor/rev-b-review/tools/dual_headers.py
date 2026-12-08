"""Build plated-slot dual-population headers, then substitute J3-J7.
Pads retain 2.54 mm centers; XH 2.50 mm array is centered in that row.
Slots 1.1 x 1.5 mm accommodate the maximum 0.18mm nominal offset at ten pins.
"""
from pathlib import Path
import pcbnew as p
R=Path(__file__).resolve().parents[1];mm=p.FromMM
for count in (6,10):
 name=f'Header_JSTXH_1x{count:02d}_Shared';f=p.FOOTPRINT(None);f.SetFPID(p.LIB_ID('Review_Connectors',name));f.SetAttributes(p.FP_THROUGH_HOLE);f.SetReference('REF**');f.SetValue(name);f.SetLibDescription('Alternative population: JST B%dB-XH-A vertical, no locating boss, or 2.54mm square-post header; plated slots; validate fit before production'%count)
 f.Reference().SetPosition(p.VECTOR2I(mm(4),mm((count-1)*1.27)));f.Reference().SetTextSize(p.VECTOR2I(mm(.8),mm(.8)));f.Reference().SetTextThickness(mm(.12));f.Value().SetVisible(False)
 source=p.FootprintLoad('/usr/share/kicad/footprints/Connector_JST.pretty',f'JST_XH_B{count}B-XH-A_1x{count:02d}_P2.50mm_Vertical');delta=(count-1)*.02
 def trans(v):return p.VECTOR2I(-v.y,v.x+mm(delta))
 for g in source.GraphicalItems():
  if not isinstance(g,p.PCB_SHAPE):continue
  q=g.Duplicate();q.SetStart(trans(g.GetStart()));q.SetEnd(trans(g.GetEnd()));f.Add(q)
 for i in range(count):
  q=p.PAD(f);q.SetNumber(str(i+1));q.SetAttribute(p.PAD_ATTRIB_PTH);q.SetLayerSet(next(iter(source.Pads())).GetLayerSet());q.SetPosition(p.VECTOR2I(0,mm(i*2.54)));q.SetShape(p.PAD_SHAPE_RECT if i==0 else p.PAD_SHAPE_OVAL);q.SetSize(p.VECTOR2I(mm(1.8),mm(2)));q.SetDrillShape(p.PAD_DRILL_SHAPE_OBLONG);q.SetDrillSize(p.VECTOR2I(mm(1.1),mm(1.5)));f.Add(q)
 p.PCB_IO_MGR.FindPlugin(p.PCB_IO_MGR.KICAD_SEXP).FootprintSave(str(R/'Review_Connectors.pretty'),f)
b=p.LoadBoard(str(R/'monitor-board.kicad_pcb'));removed=[]
for old in list(b.GetFootprints()):
 if old.GetReference() not in ('J3','J4','J5','J6','J7'):continue
 count=6 if old.GetReference()=='J7' else 10;f=p.FootprintLoad(str(R/'Review_Connectors.pretty'),f'Header_JSTXH_1x{count:02d}_Shared');f.SetFPID(p.LIB_ID('Review_Connectors',f'Header_JSTXH_1x{count:02d}_Shared'));f.SetReference(old.GetReference());f.SetValue(old.GetValue());f.SetPath(old.GetPath());f.SetPosition(old.GetPosition());f.SetOrientation(old.GetOrientation())
 nets={q.GetNumber():q.GetNetname() for q in old.Pads()}
 for q in f.Pads():q.SetNet(b.GetNetsByName()[nets[q.GetNumber()]])
 b.Remove(old);removed.append(old);b.Add(f)
tracks=list(b.GetTracks());zones=list(b.Zones())
for t in tracks:b.Remove(t)
for z in zones:b.Remove(z)
p.SaveBoard(str(R/'monitor-board.kicad_pcb'),b)
print('Five dual-population footprints installed; old routing removed.')
