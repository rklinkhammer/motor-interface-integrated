#!/usr/bin/env python3
"""Add an underside assembly/service legend inside the carrier socket rows."""
import pcbnew as p
from pathlib import Path
H=Path(__file__).resolve().parents[1];path=str(H/'motor-board.kicad_pcb');b=p.LoadBoard(path)
old=[d for d in b.GetDrawings() if d.GetClass()=='PCB_TEXT' and d.GetLayer()==p.B_SilkS]
for d in old:b.Remove(d)
lines=['MOTOR REV C 2L','2oz / 100x95','J7 ODD=SIGNAL','EVEN=GND','NO SHUNTS ON J7','JP3-9 1-2 NORMAL','JP16-20 1-2 HIGH','2-3 LOW; OPEN EXT','J1:12V GND','J2:M0 M1','J5:5V GND QA QB','J3:3V3 PWM DIR','QA QB GND','J4:3V3 GND SDA','SCL ALERT FAULT','PERMIT ADC STOP','STOP (pins 1-10)']
for i,s in enumerate(lines):
 t=p.PCB_TEXT(b);t.SetText(s);t.SetPosition(p.VECTOR2I(p.FromMM(49.3),p.FromMM(32+i*1.5)));t.SetLayer(p.B_SilkS);t.SetTextSize(p.VECTOR2I(p.FromMM(.8),p.FromMM(.8)));t.SetTextThickness(p.FromMM(.12));t.SetMirrored(True);b.Add(t)
p.SaveBoard(path,b)
