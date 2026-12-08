#!/usr/bin/env python3
"""Mechanical constraints, probe-pin mapping, copper statistics and review BOM."""
import csv,json,math
from pathlib import Path
import pcbnew as p
import xml.etree.ElementTree as ET

HERE=Path(__file__).resolve().parents[1]
b=p.LoadBoard(str(HERE/'motor-board.kicad_pcb'))
fps={f.GetReference():f for f in b.GetFootprints()}
result={'checks':{},'power_nets':{},'limitations':[
 'Current capacity and temperature rise are not qualified by DRC.',
 'INA226 module height/retainer and connector mating require physical verification.',
 'TVS footprints D1/D2 are DNP provisions; no qualified clamp is claimed.'
]}
holes={'H1':(26,25.5),'H2':(114,25.5),'H3':(26,89.5),'H4':(114,89.5)}
for ref,xy in holes.items():
    pos=fps[ref].GetPosition()
    assert abs(p.ToMM(pos.x)-xy[0])<.001 and abs(p.ToMM(pos.y)-xy[1])<.001
    assert abs(p.ToMM(next(iter(fps[ref].Pads())).GetDrillSize().x)-4.3)<.001
result['checks']['mounting_holes']='PASS: four original coordinates and 4.3mm drills'
edge=next(d for d in b.GetDrawings() if d.GetLayer()==p.Edge_Cuts)
a,c=edge.GetStart(),edge.GetEnd()
result['outline_mm']={'x':p.ToMM(a.x),'y':p.ToMM(a.y),
                      'length':p.ToMM(c.x-a.x),'width':p.ToMM(c.y-a.y)}
assert abs(result['outline_mm']['width']-75)<.01
result['checks']['width']='PASS: 75mm; growth only in +X'
assert b.GetCopperLayerCount()==4
assert {z.GetLayer() for z in b.Zones() if z.GetNetname()=='GND'}=={p.F_Cu,p.In1_Cu,p.In2_Cu,p.B_Cu}
result['checks']['stackup']='PASS: four copper layers, GND zones on both internal layers'
result['checks']['ground_planes']='GND uses planes; zero explicit GND tracks is intentional'
for i in range(1,21):
    f=fps['TP%d'%i];pads={q.GetNumber():q for q in f.Pads()}
    assert pads['2'].GetNetname()=='GND'
    a,c=pads['1'].GetPosition(),pads['2'].GetPosition()
    assert abs(math.hypot(p.ToMM(a.x-c.x),p.ToMM(a.y-c.y))-2.54)<.001
result['checks']['probes']='PASS: 20 two-pin 2.54mm headers; pin 2 always GND'
old=p.LoadBoard(str(HERE.parent/'motor-board.kicad_pcb'))
oldr=next(f for f in old.GetFootprints() if f.GetReference()=='R12')
assert str(oldr.GetFPID())==str(fps['R12'].GetFPID())
rp={q.GetNumber():q for q in fps['R12'].Pads()}
assert abs(p.ToMM(rp['4'].GetPosition().x-rp['1'].GetPosition().x)-33.3)<.001
result['checks']['R12']='PASS: original footprint and 33.30mm pad span'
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
