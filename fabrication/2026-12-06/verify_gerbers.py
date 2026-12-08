from pathlib import Path
import json,math,warnings
from gerbonara import LayerStack
from gerbonara.graphic_objects import Line,Flash
import cairosvg
warnings.filterwarnings('ignore',message='.*G90 header statement.*')
ROOT=Path(__file__).resolve().parent
for folder in sorted(ROOT.glob('*layer')):
 s=LayerStack.open(folder/'gerbers');s.graphic_layers=dict(sorted(s.graphic_layers.items(),key=lambda kv:{'outline':0,'silk':1,'mask':2,'copper':3}.get(kv[0][1],0)));meta=json.loads((folder/'reports/fabrication-checks.json').read_text());coppers=[k for k in s.graphic_layers if k[1]=='copper'];assert len(coppers)==len(meta['copper_layers_top_to_bottom'])
 outline=s.outline;points=[]
 for o in outline.objects:
  assert isinstance(o,Line)
  points.extend([(o.x1,o.y1),(o.x2,o.y2)])
 bounds=[min(x for x,y in points),min(y for x,y in points),max(x for x,y in points),max(y for x,y in points)];assert all(abs(x-y)<1e-6 for x,y in zip(bounds,[20,-103,120,-20]))
 assert len(s.drill_npth.objects)==len(meta['npth_holes'])
 assert sorted(round(o.aperture.diameter,6) for o in s.drill_npth.objects)==sorted(q['diameter_mm'] for q in meta['npth_holes'])
 assert all(isinstance(o,Flash) for o in s.drill_npth.objects)
 slots=[o for o in s.drill_pth.objects if isinstance(o,Line)];assert len(slots)==len(meta['slots'])
 if 'monitor' in folder.name:
  assert len(slots)==48
  for o in slots:assert abs(o.aperture.diameter-1.1)<1e-6 and abs(math.hypot(o.x2-o.x1,o.y2-o.y1)-.4)<1e-6
 expected=json.loads((folder/'reports/native-drill-geometry.json').read_text())
 for kind,layer in [('pth',s.drill_pth),('npth',s.drill_npth)]:
  got=[]
  for o in layer.objects:
   if isinstance(o,Flash):vals=[o.x,o.y,o.aperture.diameter,0,0,0]
   else:vals=[(o.x1+o.x2)/2,(o.y1+o.y2)/2,o.aperture.diameter,math.hypot(o.x2-o.x1,o.y2-o.y1),abs(o.x2-o.x1)/2,abs(o.y2-o.y1)/2]
   got.append(tuple(vals))
  assert all(any(max(abs(a-b) for a,b in zip(g,q))<0.00051 for q in expected[kind]) for g in got),(folder.name,kind,'extra or shifted drill')
  assert all(any(max(abs(a-b) for a,b in zip(g,q))<0.00051 for g in got) for q in expected[kind]),(folder.name,kind,'missing drill')
 for side in ('top','bottom'):
  colors={f'{side} copper':'#b65027',f'{side} silk':'#14286b','mechanical outline':'#111111','drill pth':'white','drill npth':'#777777'}
  svg=str(s.to_svg(side_re=side+'|mechanical',force_bounds=((19,-104),(121,-19)),colors=colors));path=folder/'previews'/('gerber-'+side+'.svg');path.write_text(svg);cairosvg.svg2png(bytestring=svg.encode(),write_to=str(path.with_suffix('.png')),output_width=1600,background_color='white')
 for key in coppers:
  if key[0] not in ('top','bottom'):
   svg=str(s.to_svg(side_re=key[0]+'|mechanical',force_bounds=((19,-104),(121,-19)),colors={f'{key[0]} copper':'#236f8c','mechanical outline':'#111111','drill pth':'white','drill npth':'#777777'}));path=folder/'previews'/('gerber-'+key[0]+'.svg');path.write_text(svg);cairosvg.svg2png(bytestring=svg.encode(),write_to=str(path.with_suffix('.png')),output_width=1600,background_color='white')
 report={'parser':'gerbonara','all_drill_positions_sizes_and_slot_axes_match_source':True,'parsed_copper_layers':[list(k) for k in coppers],'outline_centerline_bounds_mm':bounds,'npth_count':len(s.drill_npth.objects),'pth_drill_objects':len(s.drill_pth.objects),'plated_slots':len(slots),'slot_dimensions_verified':bool(slots),'renders':'Generated from exported Gerbers and Excellon, all viewed from top (bottom not mirrored).'}
 (folder/'reports/gerber-verification.json').write_text(json.dumps(report,indent=2)+'\n');print(folder.name,report)
