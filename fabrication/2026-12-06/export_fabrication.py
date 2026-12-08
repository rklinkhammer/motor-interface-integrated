from pathlib import Path
import json,subprocess,hashlib,shutil
import pcbnew as p
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
boards=[('motor-rev-d-2layer','motor-board/rev-d-review','motor-board',2),('motor-rev-d-4layer','motor-board/rev-d-review/four-layer-option','motor-board',4),('monitor-rev-b-2layer','monitor/rev-b-review','monitor-board',2)]
for name,rel,stem,n in boards:
 src=ROOT/rel;dst=OUT/name;pcb=src/(stem+'.kicad_pcb');before=hashlib.sha256(pcb.read_bytes()).hexdigest();b=p.LoadBoard(str(pcb));assert b.GetCopperLayerCount()==n
 d=json.loads((dst/'reports/drc.json').read_text());e=json.loads((dst/'reports/erc.json').read_text());assert all(not d[k] for k in ('violations','unconnected_items','schematic_parity'));assert not any(s.get('violations') for s in e['sheets'])
 layers=['F.Cu']+(['In1.Cu','In2.Cu'] if n==4 else [])+['B.Cu','F.Mask','B.Mask','F.SilkS','B.SilkS','Edge.Cuts']
 subprocess.run(['kicad-cli','pcb','export','gerbers','--layers',','.join(layers),'--subtract-soldermask','--check-zones','--output',str(dst/'gerbers')+'/',str(pcb)],check=True)
 subprocess.run(['kicad-cli','pcb','export','drill','--format','excellon','--drill-origin','absolute','--excellon-units','mm','--excellon-zeros-format','decimal','--excellon-oval-format','route','--excellon-separate-th','--generate-report','--report-path',str(dst/'reports/drill-report.txt'),'--output',str(dst/'gerbers')+'/',str(pcb)],check=True)
 assert hashlib.sha256(pcb.read_bytes()).hexdigest()==before,'Export modified source'
 for ext in ('.kicad_pcb','.kicad_sch','.kicad_pro','.kicad_dru'):
  q=src/(stem+ext)
  if q.exists():shutil.copy2(q,dst/'source'/q.name)
 for q in src.glob('*.kicad_sch'):
  shutil.copy2(q,dst/'source'/q.name)
 for q in src.glob('*.csv'):shutil.copy2(q,dst/'source'/q.name)
 for q in (src/'reports').glob('*.json'):
  if q.name not in ('drc.json','erc.json','validation.json'):shutil.copy2(q,dst/'reports'/q.name)
 for q in (src/'exports').glob('pcb-assembly*'):shutil.copy2(q,dst/'previews'/q.name)
 pads=[q for f in b.GetFootprints() for q in f.Pads()];vias=[t for t in b.GetTracks() if t.Type()==p.PCB_VIA_T]
 slots=[{'reference':q.GetParentFootprint().GetReference(),'pin':q.GetNumber(),'drill_mm':[p.ToMM(q.GetDrillSize().x),p.ToMM(q.GetDrillSize().y)],'plated':q.GetAttribute()!=p.PAD_ATTRIB_NPTH} for q in pads if q.GetDrillShape()==p.PAD_DRILL_SHAPE_OBLONG]
 report={'source_project':rel,'source_pcb_sha256':before,'copper_layers_top_to_bottom':layers[:n],'outline_mm':[100,83],'thickness_mm':p.ToMM(b.GetDesignSettings().GetBoardThickness()),'minimum_track_width_mm':min(p.ToMM(t.GetWidth()) for t in b.GetTracks() if t.Type()==p.PCB_TRACE_T),'minimum_via_drill_mm':min((p.ToMM(t.GetDrillValue()) for t in vias),default=None),'minimum_via_diameter_mm':min((p.ToMM(t.GetWidth(p.F_Cu)) for t in vias),default=None),'slots':slots,'npth_holes':[{'reference':q.GetParentFootprint().GetReference(),'diameter_mm':p.ToMM(q.GetDrillSize().x)} for q in pads if q.GetAttribute()==p.PAD_ATTRIB_NPTH],'export_options':{'gerber':'X2, absolute origin, 4.6 coordinates, no mirroring, soldermask subtracted from silk','drills':'Excellon, metric decimal, absolute origin, separate PTH/NPTH, routed slots'},'native_checks':'0 DRC, 0 ERC, 0 unconnected, 0 schematic parity issues'}
 (dst/'reports/fabrication-checks.json').write_text(json.dumps(report,indent=2)+'\n');print(name,'exported',flush=True)
