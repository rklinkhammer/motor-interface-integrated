from pathlib import Path
import pcbnew as p
R=Path(__file__).resolve().parents[1];b=p.LoadBoard(str(R/'monitor-board.kicad_pcb'));removed=[]
for f in list(b.GetFootprints()):
 r=f.GetReference()
 if r.startswith('H'):f.SetBoardOnly(True)
 if r in ('J3','J4','J5','J6','J7'):
  n=6 if r=='J7' else 10;f.SetFPID(p.LIB_ID('Review_Connectors',f'Header_JSTXH_1x{n:02d}_Shared'))
  for q in f.Pads():q.SetDrillSize(p.VECTOR2I(p.FromMM(1.1),p.FromMM(1.5)))
 if r not in ('Q2','C1','C3'):continue
 lib,name=('Package_TO_SOT_THT','TO-92_Inline_Wide') if r=='Q2' else ('Capacitor_THT','CP_Radial_D5.0mm_P2.50mm')
 new=p.FootprintLoad('/usr/share/kicad/footprints/'+lib+'.pretty',name);new.SetFPID(p.LIB_ID(lib,name));new.SetReference(r);new.SetValue(f.GetValue());new.SetPosition(f.GetPosition());new.SetOrientation(f.GetOrientation());new.SetPath(f.GetPath());new.Value().SetVisible(False)
 nets={q.GetNumber():q.GetNetname() for q in f.Pads()}
 for q in new.Pads():q.SetNet(b.GetNetsByName()[nets[q.GetNumber()]])
 b.Remove(f);removed.append(f);b.Add(new)
tracks=[t for t in b.GetTracks() if t.GetNetname() in ('/Q2_B','/ENABLE')]
for t in tracks:b.Remove(t)
p.SaveBoard(str(R/'monitor-board.kicad_pcb'),b)
for n in (6,10):
 f=p.FootprintLoad(str(R/'Review_Connectors.pretty'),f'Header_JSTXH_1x{n:02d}_Shared')
 for q in f.Pads():q.SetDrillSize(p.VECTOR2I(p.FromMM(1.1),p.FromMM(1.5)))
 p.PCB_IO_MGR.FindPlugin(p.PCB_IO_MGR.KICAD_SEXP).FootprintSave(str(R/'Review_Connectors.pretty'),f)
for n in ('monitor-board.kicad_sch','tools/gen_schematic.py'):
 path=R/n;s=path.read_text().replace('Package_TO_SOT_THT:TO-92_Inline"','Package_TO_SOT_THT:TO-92_Inline_Wide"').replace('Capacitor_THT:CP_Radial_D5.0mm_P2.00mm','Capacitor_THT:CP_Radial_D5.0mm_P2.50mm');path.write_text(s)
path=R/'tools/dual_headers.py';s=path.read_text().replace('Slots 1.0 x 1.4 mm','Slots 1.1 x 1.5 mm').replace('p.VECTOR2I(mm(1),mm(1.4))','p.VECTOR2I(mm(1.1),mm(1.5))').replace("f.SetReference(old.GetReference());", "f.SetFPID(p.LIB_ID('Review_Connectors',f'Header_JSTXH_1x{count:02d}_Shared'));f.SetReference(old.GetReference());");path.write_text(s)
