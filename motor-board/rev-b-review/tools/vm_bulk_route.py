#!/usr/bin/env python3
"""Add the short, wide VM-to-bulk route. Requires subsequent native DRC."""
import pcbnew as p
from pathlib import Path
root=Path(__file__).resolve().parents[1];path=str(root/'motor-board.kicad_pcb')
b=p.LoadBoard(path);nets=b.GetNetsByName()
for width,pts in [(1.3,[(58.33,61.23),(58.33,65.33),(59,66)]),(2,[(59,66),(59,73),(57,75)])]:
 for a,c in zip(pts,pts[1:]):
  t=p.PCB_TRACK(b);t.SetStart(p.VECTOR2I(p.FromMM(a[0]),p.FromMM(a[1])));t.SetEnd(p.VECTOR2I(p.FromMM(c[0]),p.FromMM(c[1])));t.SetWidth(p.FromMM(width));t.SetLayer(p.B_Cu);t.SetNet(nets['VM']);t.SetLocked(True);b.Add(t)
p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(path,b)
