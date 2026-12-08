from pathlib import Path
import pcbnew as p
R=Path(__file__).resolve().parents[1];b=p.LoadBoard(str(R/'monitor-board.kicad_pcb'));mm=p.FromMM;old=[d for d in b.GetDrawings() if isinstance(d,p.PCB_TEXT)]
for d in old:b.Remove(d)
def text(s,x,y,angle=0,layer=p.F_SilkS,size=.8):
 t=p.PCB_TEXT(b);t.SetText(s);t.SetPosition(p.VECTOR2I(mm(x),mm(y)));t.SetTextSize(p.VECTOR2I(mm(size),mm(size)));t.SetTextThickness(mm(.12));t.SetTextAngle(p.EDA_ANGLE(angle,p.DEGREES_T));t.SetLayer(layer);t.SetMirrored(layer==p.B_SilkS);b.Add(t)
for s,x,y,a in [('J3 MON0',28.5,44.5,90),('J5 MON2',119,44.5,90),('J4 MON1',28.5,73.5,90),('J6 MON3',119,73.5,90),('J7',81.2,98.2,90),('J9 STOP',104.8,94.7,0)]:text(s,x,y,a)
for f in b.GetFootprints():
 r=f.GetReference();f.Value().SetVisible(False)
 if r in ('J3','J4','J5','J6','J7','J9'):f.Reference().SetVisible(False)
 if r.startswith('R') and not r.startswith('RN'):
  # Dense axial resistor rows: center reference inside body outline.
  f.Reference().SetVisible(True)
  pads=list(f.Pads());x=sum(p.ToMM(q.GetPosition().x) for q in pads)/len(pads);y=sum(p.ToMM(q.GetPosition().y) for q in pads)/len(pads)
  f.Reference().SetPosition(p.VECTOR2I(mm(x),mm(y)));f.Reference().SetTextAngle(p.EDA_ANGLE(90 if abs(f.GetOrientationDegrees())==90 else 0,p.DEGREES_T));f.Reference().SetTextSize(p.VECTOR2I(mm(.8),mm(.8)));f.Reference().SetTextThickness(mm(.12))
 if r=='C2':f.Reference().SetPosition(p.VECTOR2I(mm(52.5),mm(82.3)));f.Reference().SetTextAngle(p.EDA_ANGLE(0,p.DEGREES_T))
 if r in ('Q2','C1','C3'):f.Reference().SetTextSize(p.VECTOR2I(mm(.8),mm(.8)));f.Reference().SetTextThickness(mm(.12))
for r,x,y,a in [('Q2',99.5,37,90),('C1',62.7,91,90),('C3',89.5,71.5,90),('J2',82.62,21.1,0),('U1',65,41,0),('C5',59.7,66,90),('C6',55.5,58.2,0),('C7',67.5,58.2,0),('C9',106.5,44,0)]:
 f=next(f for f in b.GetFootprints() if f.GetReference()==r);f.Reference().SetPosition(p.VECTOR2I(mm(x),mm(y)));f.Reference().SetTextAngle(p.EDA_ANGLE(a,p.DEGREES_T))
for i,s in enumerate(['MONITOR REV B - 100x83','J3-6: 1=3V3 2=GND 3=SDA 4=SCL','5=ALERT 6=nFAULT 7=PERMIT 8=IPROPI','9-10: STOP CHAIN; UNUSED PORT: LOOPBACK','J7: 1=GND 2=HB 3=HALT 4=TX 5=RX 6=GND','JST-XH OR 0.1 HEADER - FIT ONE','JST: WIRED LOOPBACK BETWEEN 9 AND 10','J8 ARM / J9 NC STOP SWITCH']):text(s,65,34+i*2,layer=p.B_SilkS,size=.8)
p.SaveBoard(str(R/'monitor-board.kicad_pcb'),b)
