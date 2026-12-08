# PCB fabrication packages — 2026-12-06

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
