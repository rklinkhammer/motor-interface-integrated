# Monitor board Rev B — assembly and connector review

Fabrication exports prepared 2026-12-06: [Gerber ZIP packages and order settings](../../fabrication/2026-12-06/README.md).
Native checks pass; hardware and assembly qualification remains pending.

This is a separate review project; Rev A is preserved. Open
[monitor-board.kicad_pro](monitor-board.kicad_pro) and
[monitor-board.kicad_sch](monitor-board.kicad_sch).

## Mechanical changes

The board is **100 x 83 mm**, two layers. The four 4.3 mm M4 mounting
holes are now on **88 x 72 mm centers**: the top holes are unchanged and the
bottom pair moved down 8 mm. ESP32 module placement is unchanged. J2 is 6.5 mm left and 1.5 mm inward from Rev A, opening space beside U3
and a routing channel at the wider clearance.
**J3/J4 share the left column and J5/J6 share the right column.** Their
vertical pin-1 spacing is 29 mm. Four nearby resistors moved inward, and J9
STOP moved to the bottom extension to clear the lower JST housings.
J1, J7, J10, J11 and J9 sit near the bottom edge, with the housings inside
the outline. J7 is rotated 180 degrees from the previous review: viewed from
the component side, pins 1–6 now run left to right. Electrical pin numbers and
cable signal assignments are unchanged. J9 is now a horizontal row of two
pins accepting either a vertical JST-XH connector or a standard header.
The lower component area is spread into the space released by the edge-mounted
connectors. The left resistor columns now have 5.5–6 mm center spacing (previously
3–3.5 mm in the crowded rows), and the right resistor columns have 5.5–6 mm
spacing. C6/C7 battery-sense filters move below the ESP32, opening the top strip.
The ESP32, edge connectors and mounting holes retain the preceding review
positions. J2 and R15 shift left within the top strip; J2 keeps its orientation
and pinout. U5 moves downward, C9 sits above it, and J8 ARM moves within the lower
component area. Component values and electrical connections are unchanged.

Positions are recorded in placement.json. Housing courtyards are included in the
[assembly preview](exports/pcb-assembly.png).

J3, J4, J5, J6, J7 and J9 each accept **one of two alternative populations**:

| References | Standard header option | JST-XH vertical option | Cable housing |
|---|---|---|---|
| J3–J6 | 1x10, 2.54 mm pitch, nominal 0.64 mm square posts | B10B-XH-A, without locating boss | XHP-10 |
| J7 | 1x6, 2.54 mm pitch, nominal 0.64 mm square posts | B6B-XH-A, without locating boss | XHP-6 |
| J9 | 1x2, 2.54 mm pitch, nominal 0.64 mm square posts | B2B-XH-A, without locating boss | XHP-2 |

The connector cavity and pin-1 marking correspond to the JST option. All pin
numbers and electrical connections are unchanged. Use the matching JST crimp
contacts for the selected wire gauge; XH is not a universal name for other JST
families or 2.54 mm lookalikes.

**Shared footprint construction:** pads stay on 2.54 mm centers. The 2.50 mm
JST pin array is centered in the row (0.18 mm shift at pin 1 for ten pins,
0.10 mm for six pins, 0.02 mm for two pins). Finished plated slots are nominally **1.1 x 1.5 mm**, with
the long direction along the row; copper pads are 1.8 x 2.0 mm. This accommodates
both nominal pin arrays without bending connector pins. It is a custom dual-use
land pattern, not JST's standard round-hole recommendation. Confirm finished
slot dimensions/tolerances with the fabricator and test the intended header
and genuine JST parts on a fit coupon or prototype before production. The fit
report checks nominal 0.64 mm square-pin corners; it is not a physical fit test.

The supplied 0.1-inch-header cable and a JST cable are alternative assemblies;
a JST cable housing does not mate to a bare standard header.

## STOP-chain and connector pinouts

Per the selected assembly preference, **no extra STOP-bypass jumpers were added**.
For an unused MON port populated with JST-XH, use an XHP-10 loopback plug with
**only pins 9 and 10 connected**. With the bare 0.1-inch header population,
the original shunt across pins 9–10 remains the loopback method. All unused
ports need their loopback, and firmware must use the correct populated-channel
set. Do not jumper supply or signal pins. J8 ARM and J9 NC STOP retain their
original function.

| MON J3–J6 pin | Function |
|---|---|
| 1 | +3V3 |
| 2 | GND |
| 3 / 4 | SDA / SCL |
| 5 / 6 | Shared ALERT / channel nFAULT |
| 7 / 8 | Channel PERMIT / IPROPI |
| 9 / 10 | STOP-chain in/out; preserve daisy-chain order |

J7 pins 1–6 remain GND, HB, HALT input, TX, RX, GND. All signals are the
existing 3.3 V logic interface. Battery-balance J10/J11 retain their original
pin usage: only pin 3 is connected on each; do not connect the NC pins.

## Clearance and routing

Signal and GND netclass clearance: **0.4 mm**. Supply clearance (VBAT, +5V,
+3V3) and copper-pour clearance: **0.5 mm**. Minimum track width remains
0.2 mm; supply routing defaults to 0.8 mm. Copper stack remains the existing
two-layer stack; the motor board's 3.5 A motor-current requirement does not
apply to these monitor logic connectors.

Two additional footprint changes allow the increased clearance without adding
local exceptions: Q2 uses TO-92_Inline_Wide (2.54 mm adjacent lead spacing),
and C1/C3 use the same 5 mm body footprint with 2.5 mm lead spacing instead
of 2 mm. Q2 remains 2N3904; C1/C3 remain 10 uF, 25 V. Select compatible lead
spacing or form the leads above the board without stressing the bodies.

Signal routes are cleaned using straight/45-degree replacements, including
mixed-width chains. Remaining bends are governed by clearance, pads and junctions.
Ground pours on both layers are joined by stitching vias and explicit ground
links where routing separates the pours. The drawings include connector names, pin-1 marks and a back-side wiring legend.

## Review and validation

Final native checks: **0 DRC violations, 0 unconnected items, 0 schematic
parity issues, and 0 ERC violations**. Circuit parity verifies 59 nets, 202
connected pins and 7 NC pins.

Native ERC/DRC, schematic parity, unchanged circuit-intent checks, mechanical
checks, nominal slot-fit calculations and the assembly BOM are in reports/ and
bom-review.csv. See reports/validation.json for final results and file hashes.
Use tools/export_review.py to regenerate previews. The PCB is the source of
truth; regenerating placement/routing requires repeating cleanup, zone refill
and native DRC. Fabrication exports are linked above.

Existing circuit/firmware qualification items remain in the [Rev A notes](../README.md)
and [issue list](../ISSUES.md). No electrical function was changed by this review.

Source: [JST XH manufacturer drawing and specification](https://www.jst-mfg.com/product/pdf/eng/eXH.pdf).
