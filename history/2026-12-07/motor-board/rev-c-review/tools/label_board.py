#!/usr/bin/env python3
"""Add functional header labels, defaults and silk references to the review PCB."""
import json
from pathlib import Path
import pcbnew as p
import silkscreen_pass as silk

HERE=Path(__file__).resolve().parents[1]
BOARD=HERE/'motor-board.kicad_pcb'
mm=p.FromMM
names={
 'JP3':'EN','JP4':'PH','JP5':'SLP','JP6':'OFF','JP7':'PMT',
 'JP8':'VDD','JP9':'ENC','JP10':'ITRIP','JP11':'MODE','JP12':'SR','JP13':'DIAG',
 'JP14':'FAULT','JP15':'IPROPI','JP16':'B-EN','JP17':'B-PH','JP18':'B-SLP',
 'JP19':'B-OFF','JP20':'B-PMT',

}

def text(b,content,x,y,layer=p.F_SilkS,size=.8):
    t=p.PCB_TEXT(b);t.SetText(content);t.SetPosition(p.VECTOR2I(mm(x),mm(y)))
    t.SetTextSize(p.VECTOR2I(mm(size),mm(size)));t.SetTextThickness(mm(.13))
    t.SetLayer(layer)
    if layer==p.B_SilkS:t.SetMirrored(True)
    b.Add(t)

def main():
    b=p.LoadBoard(str(BOARD))
    old_text=[d for d in b.GetDrawings() if isinstance(d,p.PCB_TEXT)]
    for d in old_text:b.Remove(d)
    for fp in b.GetFootprints():
        ref=fp.GetReference()
        if ref in names:
            # Horizontal header: all pad y coordinates coincide (except JP1).
            pads=[q for q in fp.Pads() if q.GetNumber()]
            x0=min(p.ToMM(q.GetPosition().x) for q in pads);x1=max(p.ToMM(q.GetPosition().x) for q in pads)
            y=min(p.ToMM(q.GetPosition().y) for q in pads)
            text(b,ref+' '+names[ref],(x0+x1)/2,y-2.5,size=.8)
            fp.Reference().SetVisible(False)
    labels=['ITRIP','GND','12V-IN','VIN','VM','VDD','SLEEP','DRVOFF','EN/PWM','PH/DIR','nFAULT','IPROPI','PERMIT','Q1-B','Q1-C','STOP','ADC','5V','F-MON','ENC3V3']
    for i,label in enumerate(labels):text(b,str(2*i+1)+' '+label,77,31+i*2.54,size=.8)
    text(b,'J7 DEBUG',75,27,size=.8)
    text(b,'EVEN=GND',76,29,size=.8)
    # Back-side operating legend is readable without moving a shunt.
    legend=[
      'REV C REVIEW  |  2L 2oz  |  100 x 95 mm',
      'SOURCE JP3-9: 1-2 NORMAL / 2-3 BENCH. ONE SHUNT ONLY.',
      'LEVEL JP16-20: 1-2 HIGH / 2-3 LOW / OPEN EXT @2.',
      'BENCH DEFAULT: EN PH SLP PMT LOW; OFF HIGH.',
      'JP6 BENCH BYPASSES MONITOR + STOP.',
      'JP10 CLOSED=ITRIP SET / OPEN=FLOAT (~10A).',
      'JP11: 1-2 PH/EN / OPEN IN-IN / 2-3 INDEPENDENT.',
      'JP12: 1-2 FAST / 2-3 MED / OPEN SLOW.',
      'JP13: 1-2 NORMAL / 2-3 DIAGNOSTICS. RELATCH IN SLEEP.',
      'JP14/15 CLOSED NORMAL. OPEN FAULT CAN LOOK HEALTHY.',
      'J7: ODD PINS SIGNAL / EVEN PINS GND. NO SHUNTS.',
      'J7 PIN31 IS STOP_CHAIN, NOT GND. DRVOFF CAN BE 5V.',
      'J2: M0 M1 REMOVABLE. UNPLUG ONLY WITH DRIVE OFF.',
      'J5: 5V GND QA QB. J6: REGULATED BENCH 3V3 GND.',
      '249 decoded counts / gearbox-output revolution.',
    ]
    for i,line in enumerate(legend):text(b,line,225,30+i*3.6,p.Dwgs_User,.9)
    p.SaveBoard(str(BOARD),b)
    # Place the remaining references around the reserved functional labels.
    silk.X1=20+json.loads((HERE/'placement.json').read_text())['outline'][0]
    silk.Y1=115
    silk.main()
    b=p.LoadBoard(str(BOARD))
    for fp in b.GetFootprints():
        if fp.GetReference() in names or fp.GetReference()=='J7':fp.Reference().SetVisible(False)
    p.SaveBoard(str(BOARD),b)

if __name__=='__main__':main()
