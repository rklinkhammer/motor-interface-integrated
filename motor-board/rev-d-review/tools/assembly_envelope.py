#!/usr/bin/env python3
"""Nominal carrier capacitor projection, drawing layer only; no motherboard pads."""
from pathlib import Path
import pcbnew as p
ROOT=Path(__file__).resolve().parents[1];path=ROOT/'motor-board.kicad_pcb';b=p.LoadBoard(str(path))
old=[d for d in b.GetDrawings() if d.GetLayer()==p.Dwgs_User]
for d in old:b.Remove(d)
for coords in [(51.25,64,61.25,80),(50.75,63.5,61.75,80.5)]:
 s=p.PCB_SHAPE(b);s.SetShape(p.SHAPE_T_RECT);x0,y0,x1,y1=coords;s.SetStart(p.VECTOR2I(p.FromMM(x0),p.FromMM(y0)));s.SetEnd(p.VECTOR2I(p.FromMM(x1),p.FromMM(y1)));s.SetLayer(p.Dwgs_User);s.SetWidth(p.FromMM(.12));b.Add(s)
p.SaveBoard(str(path),b)
