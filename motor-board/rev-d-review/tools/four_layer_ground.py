#!/usr/bin/env python3
"""Review stackup: 2 oz outer copper, 1 oz internal ground, 1.6 mm nominal.
Dielectric dimensions are a proposal to confirm with the selected fabricator.
"""
from pathlib import Path
import re,sys,pcbnew as p
H=Path(__file__).resolve().parents[1];path=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else H/'motor-board.kicad_pcb';b=p.LoadBoard(str(path));b.SetCopperLayerCount(4)
nets=b.GetNetsByName();removed=[]
edge=b.GetBoardEdgesBoundingBox();x0,y0,x1,y1=[p.ToMM(v) for v in (edge.GetLeft(),edge.GetTop(),edge.GetRight(),edge.GetBottom())]
for t in list(b.GetTracks()):
 if t.GetNetname()=='GND' and not t.IsLocked():b.Remove(t);removed.append(t)
for z in list(b.Zones()):
 if z.GetLayer() in (p.In1_Cu,p.In2_Cu):b.Remove(z);removed.append(z)
for layer in (p.In1_Cu,p.In2_Cu):
 z=p.ZONE(b);z.SetLayer(layer);z.SetNet(nets['GND']);chain=p.SHAPE_LINE_CHAIN()
 for x,y in [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]:chain.Append(p.VECTOR2I(p.FromMM(x),p.FromMM(y)))
 chain.SetClosed(True);z.Outline().AddOutline(chain);z.SetLocalClearance(p.FromMM(.5));z.SetMinThickness(p.FromMM(.25));z.SetPadConnection(p.ZONE_CONNECTION_THERMAL);z.SetThermalReliefGap(p.FromMM(.5));z.SetThermalReliefSpokeWidth(p.FromMM(.4));b.Add(z)
for d in b.GetDrawings():
 if isinstance(d,p.PCB_TEXT) and d.GetText()=='REV D / 2L 2oz':d.SetText('REV D / 4L 2oz')
p.SaveBoard(str(path),b)
s=path.read_text();start=s.index('\n\t\t(stackup');end=s.index('\n\t\t(pad_to_mask_clearance',start)
stack='\n\t\t(stackup\n'
for layer,kind,thick in [('F.SilkS','Top Silk Screen',None),('F.Paste','Top Solder Paste',None),('F.Mask','Top Solder Mask',.01),('F.Cu','copper',.07),('dielectric 1','prepreg',.2),('In1.Cu','copper',.035),('dielectric 2','core',.97),('In2.Cu','copper',.035),('dielectric 3','prepreg',.2),('B.Cu','copper',.07),('B.Mask','Bottom Solder Mask',.01),('B.Paste','Bottom Solder Paste',None),('B.SilkS','Bottom Silk Screen',None)]:
 stack+=f'\t\t\t(layer "{layer}" (type "{kind}")'
 if thick is not None:stack+=f' (thickness {thick})'
 if layer.startswith('dielectric'):stack+=' (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02)'
 stack+=')\n'
stack+='\t\t\t(copper_finish "None") (dielectric_constraints no)\n\t\t)'
path.write_text(s[:start]+stack+s[end:])
