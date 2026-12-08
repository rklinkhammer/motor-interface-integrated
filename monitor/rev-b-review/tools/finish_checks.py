from pathlib import Path
import pcbnew as p
import json
R=Path(__file__).resolve().parents[1];path=R/'monitor-board.kicad_pcb';b=p.LoadBoard(str(path));report=json.loads((R/'reports/drc.json').read_text());changes=[];removed=[]
for t in b.GetTracks():
 if t.Type()==p.PCB_TRACE_T and t.GetWidth()<p.FromMM(.2):t.SetWidth(p.FromMM(.2));changes.append('Widened '+t.GetNetname()+' to 0.2mm')
ids={i['uuid'] for e in report['violations'] if e['type']=='starved_thermal' for i in e['items']}
for f in b.GetFootprints():
 for pad in f.Pads():
  if pad.m_Uuid.AsString() in ids:pad.SetLocalZoneConnection(p.ZONE_CONNECTION_FULL);changes.append('Solid ground: '+f.GetReference()+'.'+pad.GetNumber())
if not report['unconnected_items']:
 ids={i['uuid'] for e in report['violations'] if e['type']=='track_dangling' for i in e['items']}
 removed=[t for t in b.GetTracks() if t.m_Uuid.AsString() in ids]
 for t in removed:b.Remove(t);changes.append('Removed dangling stub '+t.GetNetname())
p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(path),b);(R/'reports/finish-actions.json').write_text(json.dumps(changes,indent=2)+'\n');print(changes)
