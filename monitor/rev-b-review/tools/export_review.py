from pathlib import Path
import subprocess,cairosvg
R=Path(__file__).resolve().parents[1];out=R/'exports';out.mkdir(exist_ok=True)
for name,layers,bw,mirror in [('pcb-assembly','F.SilkS,F.CrtYd,Edge.Cuts',True,False),('pcb-top','F.Cu,F.SilkS,Edge.Cuts',False,False),('pcb-bottom','B.Cu,B.SilkS,Edge.Cuts',False,True)]:
 cmd=['kicad-cli','pcb','export','svg','--mode-single','--layers',layers,'--page-size-mode','2','--exclude-drawing-sheet','-o',str(out/(name+'.svg'))]
 if bw:cmd+=['--black-and-white']
 if mirror:cmd+=['--mirror']
 subprocess.run(cmd+[str(R/'monitor-board.kicad_pcb')],check=True);cairosvg.svg2png(url=str(out/(name+'.svg')),write_to=str(out/(name+'.png')),output_width=1700,background_color='white')
subprocess.run(['kicad-cli','sch','export','svg','-o',str(out)+'/',str(R/'monitor-board.kicad_sch')],check=True)
for svg in out.glob('monitor-board*.svg'):cairosvg.svg2png(url=str(svg),write_to=str(svg.with_suffix('.png')),output_width=2400,background_color='white')
