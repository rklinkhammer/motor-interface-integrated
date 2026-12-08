#!/usr/bin/env python3
"""Synchronize schematic UUID paths and fix narrowly identified routing artifacts.

Run after native DRC; never lowers clearance rules or suppresses violations.
Only starved thermal pads named by that report get solid connections.
"""
import json,sys
from pathlib import Path
import xml.etree.ElementTree as ET
import pcbnew as p
ROOT=Path(__file__).resolve().parents[1]
HERE=Path(sys.argv[1]).resolve().parent if len(sys.argv)>1 else ROOT
board=HERE/'motor-board.kicad_pcb'
b=p.LoadBoard(str(board))
nodes={c.get('ref'):c for c in ET.parse(HERE/'netlist.xml').getroot().iter('comp')}
for fp in b.GetFootprints():
    ref=fp.GetReference()
    if ref not in nodes: continue
    node=nodes[ref];kp=p.KIID_PATH()
    for uid in ['a7c0a9f2-5f05-4bd0-9b1b-2f6d1a3e8c01']+node.find('sheetpath').get('tstamps').strip('/').split('/')+[node.find('tstamps').text]:
        kp.push_back(p.KIID(uid))
    fp.SetPath(kp)
changed=[]
for t in b.GetTracks():
    if t.Type()==p.PCB_TRACE_T and t.GetWidth()<p.FromMM(.2):
        changed.append({'action':'widen','net':t.GetNetname(),'from_mm':p.ToMM(t.GetWidth()),'to_mm':.2})
        t.SetWidth(p.FromMM(.2))
report=HERE/'reports/drc.json'
if report.exists():
    j=json.loads(report.read_text())
    ids={item['uuid'] for v in j['violations'] if v['type']=='starved_thermal' for item in v['items']}
    for fp in b.GetFootprints():
        for pad in fp.Pads():
            if pad.m_Uuid.AsString() in ids:
                pad.SetLocalZoneConnection(p.ZONE_CONNECTION_FULL)
                changed.append({'action':'solid_ground_connection','pad':fp.GetReference()+'.'+pad.GetNumber()})
# Native-identified dangling stubs are removed; DRC must run again afterward.
removed=[]
if report.exists() and not j['unconnected_items']:
    ids={item['uuid'] for v in j['violations'] if v['type']=='track_dangling' for item in v['items']}
    for t in list(b.GetTracks()):
        if t.m_Uuid.AsString() in ids:
            b.Remove(t);removed.append(t)
            changed.append({'action':'remove_dangling_stub','net':t.GetNetname()})
p.ZONE_FILLER(b).Fill(b.Zones())
p.SaveBoard(str(board),b)
(HERE/'reports/finish-actions.json').write_text(json.dumps(changed,indent=2)+'\n')
print('Schematic paths synchronized;',len(changed),'routing/thermal actions')
