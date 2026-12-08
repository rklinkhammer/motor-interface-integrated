#!/usr/bin/env python3
"""Functional labels for the compact Rev D service interface."""
import json
from pathlib import Path
import pcbnew as p
import silkscreen_pass as silk
HERE=Path(__file__).resolve().parents[1];BOARD=HERE/'motor-board.kicad_pcb';mm=p.FromMM
names={'JP3':'EN','JP4':'PH','JP5':'SLP','JP6':'OFF ISO','JP7':'PMT','JP8':'VDD','JP9':'ENC','JP10':'ITRIP','JP11':'MODE','JP14':'FAULT','JP15':'IPROPI'}
def text(b,content,x,y,layer=p.F_SilkS,size=.8):
 t=p.PCB_TEXT(b);t.SetText(content);t.SetPosition(p.VECTOR2I(mm(float(x)),mm(float(y))));t.SetTextSize(p.VECTOR2I(mm(size),mm(size)));t.SetTextThickness(mm(.12));t.SetLayer(layer);t.SetMirrored(layer==p.B_SilkS);b.Add(t)
def main():
 b=p.LoadBoard(str(BOARD));old=[d for d in b.GetDrawings() if isinstance(d,p.PCB_TEXT)]
 for d in old:b.Remove(d)
 for fp in b.GetFootprints():
  ref=fp.GetReference()
  if ref in names:
   pads=list(fp.Pads());x=sum(p.ToMM(q.GetPosition().x) for q in pads)/len(pads);y=min(p.ToMM(q.GetPosition().y) for q in pads)
   text(b,ref+' '+names[ref],x,y-2.5,size=.8);fp.Reference().SetVisible(False)
 for i,s in enumerate(['EN/PWM','PH/DIR','SLEEP','DRVOFF','nFAULT','IPROPI']):text(b,str(2*i+1)+' '+s,82,32+i*2.54,size=.8)
 text(b,'J7 EVEN=GND',80,28.5,size=.8)
 for i,s in enumerate(['VIN','VM','VDD','GND']):text(b,s,72+i*2.54,51.4,size=.8)
 text(b,'J8 POWER',76,49,size=.8)
 text(b,'STOP',25.5,82,size=.8)
 text(b,'GND',32.3,84,size=.8)
 text(b,'J9',22.4,83.6,size=.8)
 text(b,'C9',56.25,68,size=.8)
 text(b,'ON U1',56.25,71,size=.8)
 text(b,'10x16',56.25,74,size=.8)
 text(b,'MAX',56.25,77,size=.8)
 for i,s in enumerate(['REV D / 2L 2oz','C9 ON CARRIER','JP3-5,7-9:','1-2 NORMAL','2-3 BENCH','JP6 CLOSED NORMAL','OPEN=Q1 ISOLATED','JP10 CLOSED SET','OPEN FLOAT ~10A','JP11 CLOSED PH/EN','OPEN IN/IN','JP14/15 CLOSED','J7-9 NO SHUNTS','249 counts/rev']):text(b,s,51.5,32+i*1.6,p.B_SilkS,.8)
 p.SaveBoard(str(BOARD),b)
 dims=json.loads((HERE/'placement.json').read_text())['outline'];silk.X1=20+dims[0];silk.Y1=20+dims[1];silk.main()
 b=p.LoadBoard(str(BOARD))
 for f in b.GetFootprints():
  ref=f.GetReference()
  if ref.startswith('R') and not ref.startswith('RV') and ref not in ('R6','R12','R13') and f.GetOrientationDegrees() in (0,180):
   pads=list(f.Pads());xx=sum(p.ToMM(q.GetPosition().x) for q in pads)/len(pads);yy=p.ToMM(f.GetPosition().y)-2
   f.Reference().SetPosition(p.VECTOR2I(mm(xx),mm(yy)));f.Reference().SetTextAngle(p.EDA_ANGLE(0,p.DEGREES_T))
  if ref=='C8':f.Reference().SetPosition(p.VECTOR2I(mm(44.325),mm(91.1)))
  if f.GetReference() in names or f.GetReference() in ('J7','J8','J9'):f.Reference().SetVisible(False)
 p.SaveBoard(str(BOARD),b)
if __name__=='__main__':main()
