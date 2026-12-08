#!/usr/bin/env python3
"""Export native KiCad review drawings and white-background PNG previews."""
from pathlib import Path
import subprocess
import cairosvg
ROOT=Path(__file__).resolve().parents[1]
for base in (ROOT,ROOT/'four-layer-option'):
 out=base/'exports';out.mkdir(exist_ok=True)
 views={'pcb-assembly':('F.SilkS,F.CrtYd,Dwgs.User,Edge.Cuts',True,False),'pcb-top':('F.Cu,F.SilkS,Edge.Cuts',False,False),'pcb-bottom':('B.Cu,B.SilkS,Edge.Cuts',False,True)}
 if base!=ROOT:views['pcb-inner-ground']=('In1.Cu,Edge.Cuts',False,False)
 for name,(layers,bw,mirror) in views.items():
  cmd=['kicad-cli','pcb','export','svg','--mode-single','--layers',layers,'--page-size-mode','2','--exclude-drawing-sheet','-o',str(out/(name+'.svg'))]
  if bw:cmd+=['--black-and-white']
  if mirror:cmd+=['--mirror']
  subprocess.run(cmd+[str(base/'motor-board.kicad_pcb')],check=True)
  cairosvg.svg2png(url=str(out/(name+'.svg')),write_to=str(out/(name+'.png')),output_width=1700,background_color='white')
subprocess.run(['kicad-cli','sch','export','svg','-o',str(ROOT/'exports')+'/',str(ROOT/'motor-board.kicad_sch')],check=True)
for svg in (ROOT/'exports').glob('motor-board*.svg'):
 cairosvg.svg2png(url=str(svg),write_to=str(svg.with_suffix('.png')),output_width=2200,background_color='white')
