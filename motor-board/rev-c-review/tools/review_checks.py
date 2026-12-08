#!/usr/bin/env python3
"""Mechanical constraints, probe-pin mapping, copper statistics and review BOM."""
import csv,json,math,sys
from pathlib import Path
import pcbnew as p
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
HERE=Path(sys.argv[1]).resolve().parent if len(sys.argv)>1 else ROOT
b=p.LoadBoard(str(HERE/'motor-board.kicad_pcb'))
fps={f.GetReference():f for f in b.GetFootprints()}
result={'checks':{},'power_nets':{},'limitations':[
 'Current capacity and temperature rise are not qualified by DRC.',
 'INA226 module height/retainer and connector mating require physical verification.',
 'TVS footprints D1/D2 are DNP provisions; no qualified clamp is claimed.'
]}
holes={'H1':(26,25.5),'H2':(114,25.5),'H3':(26,105.5),'H4':(114,105.5)}
for ref,xy in holes.items():
    pos=fps[ref].GetPosition()
    assert abs(p.ToMM(pos.x)-xy[0])<.001 and abs(p.ToMM(pos.y)-xy[1])<.001
    assert abs(p.ToMM(next(iter(fps[ref].Pads())).GetDrillSize().x)-4.3)<.001
result['checks']['mounting_holes']='PASS: top holes unchanged; bottom row +16mm (two 8mm steps); 4.3mm drills'
edge=next(d for d in b.GetDrawings() if d.GetLayer()==p.Edge_Cuts)
a,c=edge.GetStart(),edge.GetEnd()
result['outline_mm']={'x':p.ToMM(a.x),'y':p.ToMM(a.y),
                      'length':p.ToMM(c.x-a.x),'width':p.ToMM(c.y-a.y)}
assert result['outline_mm']['width']==95 and result['outline_mm']['length']==100
result['checks']['outline']='PASS: 100 x 95mm; original length restored'
result['checks']['stackup']=str(b.GetCopperLayerCount())+' copper layers'
probe_nets=['ITRIP','GND','VIN_RAW','BUS12','VM','DRV_3V3','SLEEP','DRVOFF',
 'PWM_DRV','DIR_DRV','NFAULT','IPROPI','PERMIT','Q1_B','Q1_C','STOP_CHAIN',
 'IPROPI_F','+5V','NFAULT_MON','ENC_3V3']
pads={q.GetNumber():q for q in fps['J7'].Pads()}
assert len(pads)==40
for i,net in enumerate(probe_nets):
 a,c=pads[str(2*i+1)],pads[str(2*i+2)]
 assert a.GetNetname()==net and c.GetNetname()=='GND'
 assert abs(p.ToMM(c.GetPosition().x-a.GetPosition().x)-2.54)<.001
result['checks']['probes']='PASS: one 2x20 bank beside carrier; odd signal / even GND'
old=p.LoadBoard(str(ROOT.parent/'motor-board.kicad_pcb'))
oldfps={f.GetReference():f for f in old.GetFootprints()}
for ref in ['J3','J4']:
 assert fps[ref].GetPosition()==oldfps[ref].GetPosition()
 assert fps[ref].GetOrientationDegrees()==oldfps[ref].GetOrientationDegrees()
 assert {t.GetNumber():(t.GetPosition().x,t.GetPosition().y) for t in fps[ref].Pads()}=={t.GetNumber():(t.GetPosition().x,t.GetPosition().y) for t in oldfps[ref].Pads()}
result['checks']['J3_J4']='PASS: exact original footprint and pad coordinates, orientation and pin numbering'
oldr=oldfps['R12']
assert oldr.GetFPID().GetUniStringLibId()==fps['R12'].GetFPID().GetUniStringLibId()
oldpads={q.GetNumber():q for q in oldr.Pads()}
for q in fps['R12'].Pads():
 oq=oldpads[q.GetNumber()]
 assert q.GetPosition()-fps['R12'].GetPosition()==oq.GetPosition()-oldr.GetPosition()
 assert q.GetSize()==oq.GetSize() and q.GetDrillSize()==oq.GetDrillSize()
 assert q.GetShape()==oq.GetShape() and q.GetAttribute()==oq.GetAttribute()
rp={q.GetNumber():q for q in fps['R12'].Pads()}
assert abs(p.ToMM(rp['4'].GetPosition().x-rp['1'].GetPosition().x)-33.3)<.001
result['checks']['R12']='PASS: original library ID, pad positions/sizes/drills/shapes/types and 33.30mm span'
fronts=[]
for ref in ['J1','J2','J5']:
 fronts.append(min(p.ToMM(g.GetBoundingBox().GetLeft()) for g in fps[ref].GraphicalItems() if g.GetLayer()==p.F_CrtYd))
assert max(fronts)-min(fronts)<.1
result['checks']['terminal_alignment']='PASS: J1/J2/J5 outward-facing courtyard fronts aligned'
regpads={q.GetNumber():q for q in fps['U2'].Pads()}
for cap,pin in [('C8','1'),('C7','3')]:
 cp=next(q for q in fps[cap].Pads() if q.GetNumber()=='1').GetPosition()
 up=regpads[pin].GetPosition()
 distance=math.hypot(p.ToMM(cp.x-up.x),p.ToMM(cp.y-up.y))
 assert distance<9
 result['checks'][cap+'_proximity']='PASS: %.2fmm from regulator pin %s'%(distance,pin)

qp={q.GetNumber():q for q in fps['Q1'].Pads()}
assert abs(p.ToMM(qp['3'].GetPosition().x-qp['1'].GetPosition().x)-5.08)<.001
result['checks']['Q1']='PASS: 2.54mm adjacent hole pitch'
for net in ['VIN_RAW','BUS12','VM','OUT1','OUT2','GND']:
    ts=[t for t in b.GetTracks() if t.GetNetname()==net and t.Type()==p.PCB_TRACE_T]
    widths=[round(p.ToMM(t.GetWidth()),3) for t in ts]
    result['power_nets'][net]={'track_count':len(ts),'width_min_mm':min(widths) if widths else None,
       'width_max_mm':max(widths) if widths else None,
       'length_mm':round(sum(p.ToMM(t.GetLength()) for t in ts),2),
       'via_count':sum(t.GetNetname()==net and t.Type()==p.PCB_VIA_T for t in b.GetTracks())}
(HERE/'reports/review-checks.json').write_text(json.dumps(result,indent=2)+'\n')
nodes=list(ET.parse(HERE/'netlist.xml').getroot().iter('comp'))
with (HERE/'bom-review.csv').open('w') as f:
    w=csv.writer(f);w.writerow(['Reference','Value','Footprint','Population','Note'])
    for c in nodes:
        ref=c.get('ref')
        note={'J1':'Phoenix 1715721','J2':'Phoenix 1757242 header + 1757019 screw plug; verify mating',
              'U3':'Socket + right-angle header on module; fit/height verify',
              'U1':'Pololu 5238 socketed; verify contact rating',
              'R12':'UNCHANGED measuring span 33.30mm',
              'RV1':'Adjust with JP10 open to 8-10kohm combined with R13'}.get(ref,'')
        w.writerow([ref,c.findtext('value'),c.findtext('footprint'),'DNP' if ref in ('D1','D2') else 'FIT',note])
print(json.dumps(result,indent=2))
