from pathlib import Path
import json,hashlib,zipfile,datetime
R=Path(__file__).resolve().parent
for d in sorted(R.glob('*layer')):
 four='4layer' in d.name;motor=d.name.startswith('motor');m=json.loads((d/'reports/fabrication-checks.json').read_text());v=json.loads((d/'reports/gerber-verification.json').read_text())
 copper='2 oz outer / 1 oz inner / 1 oz inner / 2 oz outer' if four else '2 oz each side' if motor else '1 oz each side'
 layers='F_Cu.gtl -> In1_Cu.g1 -> In2_Cu.g2 -> B_Cu.gbl' if four else 'F_Cu.gtl -> B_Cu.gbl'
 text=f'''FABRICATION NOTES - {d.name}
Prepared 2026-12-06. Bare PCB fabrication, not an assembly order.

ORDER SETTINGS
Size: 100.00 x 83.00 mm, measured on Edge_Cuts centerline.
Material: FR-4. Finished thickness: nominal 1.6 mm.
Copper layers: {len(m['copper_layers_top_to_bottom'])}. Copper weight: {copper}.
Finish: lead-free HASL; ENIG is an acceptable alternative.
Solder mask: both sides, green suggested. Silkscreen: both sides, white suggested.
No controlled impedance requirement. No blind/buried vias, countersinks,
edge plating, V-scores, castellations, or stencil required.
Single board per design; no panelization supplied. Quantity chosen at ordering.
Fabricator standard dielectric construction is acceptable at the specified
finished thickness and copper weights; no exact prepreg/core dimensions mandated.

FILE MAPPING
Copper, top to bottom: {layers}
F_Mask.gts / B_Mask.gbs: top/bottom solder mask openings.
F_Silkscreen.gto / B_Silkscreen.gbo: top/bottom silkscreen.
Edge_Cuts.gm1: CLOSED BOARD OUTLINE. Route on centerline; do not add
its 0.1 mm plotting stroke to the board dimensions.
PTH.drl: plated through holes{' AND PLATED SLOTS' if not motor else ''}.
NPTH.drl: unplated holes, separate from plated drilling.
All files share the absolute origin. No file is mirrored. Do not mirror bottom
layers on import. Gerbers are X2; drills are metric decimal Excellon.
Gerber job metadata is retained outside the upload ZIP; use this layer map.

MANUFACTURING DETAILS
Minimum signal track width: {m['minimum_track_width_mm']:.3f} mm.
Minimum via drill: {m['minimum_via_drill_mm']:.3f} mm.
Minimum via pad diameter: {m['minimum_via_diameter_mm']:.3f} mm.
Some vias have a 0.10 mm nominal annular ring; vendor must support this geometry.
Four main mounting holes: finished 4.3 mm NON-PLATED, centers 88 x 72 mm.
Mask and silk are supplied separately; silk has been clipped from mask openings.
No copper geometry changes without approval. Do not convert plated holes to NPTH.
'''
 if motor:text+='''Two additional 2.2 mm NPTH holes are present for the carrier mounting.
Signal/GND clearance is 0.4 mm; power/output and pour clearance is 0.5 mm.
The original R12 Kelvin footprint retains its local 0.2 mm clearance exception.
Confirm these features and 0.2 mm signal tracks with the selected 2 oz process.
J3/J4 remain the original 2.54 mm-pitch, 1.0 mm-hole header footprints.
They are not the monitor's enlarged shared JST-XH footprints. Use the same
connector parts proven on the original board; genuine 2.50 mm XH fit depends on
hole/pin tolerances. J4 housing is close to the upper mounting hardware area.
'''
 else:text+='''IMPORTANT: 48 plated slots on J3/J4/J5/J6/J7/J9.
Finished slot size is 1.10 x 1.50 mm, not round 1.1 mm holes.
PTH Excellon uses a 1.1 mm tool with a 0.4 mm centerline route for each slot.
Do not move the slots to Edge_Cuts, or treat them as unplated routing.
These are custom dual-population footprints for 2.50 mm JST-XH and 2.54 mm headers.
Confirm finished plated-slot tolerance and fit the intended parts on a prototype.
Signal/GND clearance is 0.4 mm; supply/pour clearance is 0.5 mm.
'''
 text+='''
VALIDATION AND SCOPE
Native DRC/ERC: zero violations. Zero unconnected and schematic-parity issues.
Gerber copper-layer count and outline verified; exported drill positions,
diameters and slot axes compared with the native PCB within 0.00051 mm.
Exported copper/drill renders inspected, including both four-layer inner planes.
Electrical, thermal and assembly qualification remains pending. Gerbers are not
a certificate of motor current capability or completed hardware acceptance tests.
'''
 (d/'FABRICATION-NOTES.txt').write_text(text)
 files=[p for p in (d/'gerbers').iterdir() if p.suffix!='.gbrjob'];assert len(files)==(11 if four else 9)
 zpath=R/(d.name+'-gerbers.zip')
 with zipfile.ZipFile(zpath,'w',zipfile.ZIP_DEFLATED) as z:
  for p in sorted(files):z.write(p,p.name)
  z.write(d/'FABRICATION-NOTES.txt','FABRICATION-NOTES.txt')
 with zipfile.ZipFile(zpath) as z:assert z.testzip() is None
 manifest={'prepared_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'source_project':m['source_project'],'source_pcb_sha256':m['source_pcb_sha256'],'zip':zpath.name,'zip_sha256':hashlib.sha256(zpath.read_bytes()).hexdigest(),'files':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(files+[d/'FABRICATION-NOTES.txt'])},'native_checks':m['native_checks'],'gerber_checks':v}
 (d/'reports/package-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');print(zpath.name,zpath.stat().st_size)
(R/'README.md').write_text('''# PCB fabrication packages — 2026-12-06

Upload **one ZIP per separate board order**. Do not combine the motor alternatives.
All boards are 100 × 83 mm, FR-4, nominal 1.6 mm thick.

| Upload ZIP | Copper layers | Copper weight |
|---|---:|---|
| [Motor Rev D, two layers](motor-rev-d-2layer-gerbers.zip) | 2 | 2 oz each side |
| [Motor Rev D, four layers](motor-rev-d-4layer-gerbers.zip) | 4 | 2 oz outer / 1 oz inner |
| [Monitor Rev B](monitor-rev-b-2layer-gerbers.zip) | 2 | 1 oz each side |

Each ZIP contains only manufacturing Gerbers, separate plated/non-plated Excellon
drills and FABRICATION-NOTES.txt. Choose quantity at the vendor. Use the notes for
layer order, material/finish and drill requirements. The monitor includes **48
plated 1.1 × 1.5 mm slots**; confirm the vendor supports them. The 2 oz motor
process must support the supplied 0.2 mm features and 0.1 mm via annular rings.

All three pass fresh DRC/ERC with no unconnected or schematic-parity issues.
An independent Gerber parser verified layer counts, centerline outlines and drill
geometry; Gerber-derived copper/drill previews were visually inspected.
Reports, source snapshots, assembly previews and Gerber-derived renders are in
the corresponding directories. Source snapshots record the exact exported design;
use the original project directory (recorded in each manifest) for library-aware
editing. These packages do not establish hardware/thermal qualification.

Motor J3/J4 retain the original 2.54 mm pitch / 1.0 mm holes. The user's proven
original connector fit is preserved; these are not the monitor's custom shared
JST-XH footprints. Confirm new connector purchases against the actual parts used.
The original assembly notes still apply, including power sockets, carrier-mounted
C9 and upright INA226 module installation. No PCB design edits were made for export.

Checksums are in SHA256SUMS.txt and each reports/package-manifest.json.
''')
(R/'SHA256SUMS.txt').write_text(''.join(f'{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n' for p in sorted(R.glob('*.zip'))))
