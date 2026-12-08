# Motor board rev C — compact engineering review

2026-12-06. Separate review revision; the rev A schematic, PCB, generators,
panels and fabrication packages are unchanged. This is not a fabrication release.

Open `motor-board.kicad_pro`, then the root schematic and PCB. The schematic
has six functional child sheets, including a dedicated DEBUG sheet. `exports/` contains readable SVG previews;
`reports/` contains ERC, routing, mechanical and DRC evidence.

## Compact layout and two-layer priority

This revision targets **100 x 95 mm**, restoring the original 100 mm length
and using the newly allowed width. The prior 140 x 75 mm Rev B remains in
`../rev-b-review` for comparison; the original Rev A is unchanged.

J3 and J4 retain their exact original coordinates, orientations and pin numbering:
J3 pin 1 = (115.8,61.1), J4 pin 1 = (115.8,32.6), both 0 degrees. J4 is above
J3 with 28.5 mm pin-1 separation. Existing harness pin orders are unchanged.

Mounting holes remain 4.3 mm: H1=(26,25.5), H2=(114,25.5), H3=(26,105.5),
H4=(114,105.5). Only the bottom row moves, by +16 mm: two positions on the
original 8 mm grid. The resulting mounting spans are 88 x 80 mm (11 x 10 grid
positions). Board outline is (20,20) to (120,115).

J7 replaces the twenty scattered probe headers with **one 2x20 header beside
the H-bridge**. Each odd-numbered signal pin has an adjacent even-numbered
GND pin. Source and bench-level selectors form aligned columns beside J7.
R12 retains its original footprint and 33.30 mm Kelvin measuring span. Q1
retains the wide TO-92 footprint: 2.54 mm adjacent holes, 5.08 mm outer span.

U3 remains upright in a female socket with a right-angle male header on the
INA226 module. The 23.78 x 7 mm planar envelope is reserved; module height,
component protrusion and retention still require a physical-fit check.
U1 remains removable on socket headers with the original carrier support
holes. Verify power-contact ratings and standoff height.

## Copper and layer options

The primary design is **two layers, 2 oz copper on each side**, 1.6 mm nominal.
Signal/logic clearance is 0.3 mm, increased from the original 0.2 mm; power-net
clearance is 0.5 mm, increased from 0.3 mm. A 1 mm power separation remains
preferred where practical, rather than a guarantee at every header pad.
R12 retains its original 0.2 mm local Kelvin-pad exception. Minimum signal
track width is 0.2 mm; confirm the chosen fabricator supports this with 2 oz.

Heavier copper lowers resistance and spreads heat, but adds etching and soldering
demands. It does not replace clearance or a continuous return path. The compact
placement keeps a short, wide 1.3–2 mm path from VM to the added bulk capacitor.
Motor current, voltage drop, socket ratings and thermal rise still need physical
validation; DRC does not establish a current rating.

The **four-layer alternative in `four-layer-option/` was generated after the two-layer design**, using
the same placement, outline, holes and circuit. Its proposed stack is 2 oz outer
copper plus two 1 oz internal GND planes, 1.6 mm nominal total. It trades extra
fabrication cost for more continuous ground return and greater thermal spreading.
The proposed dielectric dimensions must be agreed with the fabricator. Copper
weight and extra layers do not establish the old carrier's failure cause.

## Validation

KiCad 10 native checks: **zero ERC violations, zero DRC violations, zero
unconnected items, zero schematic-parity issues**. The circuit-intent comparison
also verifies 60 nets, 240 connected pins and 6 deliberately unconnected pins.
Mechanical and debug pin-map assertions pass for both boards. Reports are in
`reports/` and `four-layer-option/reports/`.

| Review option | Copper | Ground return | Native PCB |
|---|---|---|---|
| Primary: two layers | 2 oz top/bottom | Outer pours plus routed connections | [Two-layer PCB](motor-board.kicad_pcb) |
| Alternative: four layers | 2 oz outer / 1 oz inner | Two internal GND planes, outer pours; separate ground tracks removed | [Four-layer PCB](four-layer-option/motor-board.kicad_pcb) |

Both use the same 100 x 95 mm outline, component positions, circuit and non-GND
routing. Four layers improve ground continuity but **do not shorten the existing
power feed or increase the carrier/socket contact rating**. The compact two-layer
power feed takes a longer route around the through-hole components; measure its
voltage drop and temperature at the intended load. Most main power traces are
2 mm, with local neckdowns; the VM-to-bulk path is 1.3–2 mm. The DNP VM-clamp branch
uses 1 mm copper. Probe branches are narrower and are not motor-current paths.
The two-layer option is the lower-cost starting point; choose four layers if the
additional return-plane continuity justifies fabrication cost and soldering heat.

Review [assembly placement](exports/pcb-assembly.png),
[two-layer top copper](exports/pcb-top.png),
[two-layer bottom copper, viewed from below](exports/pcb-bottom.png), and
[four-layer inner ground](four-layer-option/exports/pcb-inner-ground.png).
The [root schematic](motor-board.kicad_sch) is shared electrically by both options.
Both variants remain engineering reviews, not fabrication releases.

## Connectors

J1, J2 and J5 have aligned outward-facing body fronts on the left edge.
Different connector depths mean their pad rows intentionally do not coincide.

| Ref | Pin order | Proposed hardware |
|---|---|---|
| J1 | 1 regulated 12 V, 2 GND | Phoenix MKDS 1,5/2-5,08, 1715721; 5.08 mm screw terminal |
| J2 | 1 M0/OUT1, 2 M1/OUT2 | Phoenix MSTBA 2,5/2-G-5,08, 1757242 header; mating MSTB 2,5/2-ST-5,08, 1757019 screw plug; verify mating drawing before purchase |
| J5 | 1 +5 V, 2 GND, 3 QA_5, 4 QB_5 | MKDS 1,5/4-5,08 screw terminal; encoder stays connected when J2 is removed |
| J3 | FPGA_3V3, PWM/IN1, DIR/IN2, QA_3V3, QB_3V3, GND | Existing 1×6 pin order retained |
| J4 | MON_3V3, GND, SDA, SCL, ALERT, nFAULT, PERMIT, IPROPI_F, STOP, STOP | Existing 1×10 pin order retained |
| J6 | 1 external regulated BENCH_3V3, 2 GND | 1×2 header; **3.3 V only** |

J2 disconnects both winding leads without loosening screws. Remove/reinsert
only with drive inhibited and the motor stopped. It is a service connector,
not a load-break switch. OUT1/OUT2 are switched outputs, neither is ground.

## Jumper defaults

All 1×3 source selectors have pin 2 as common. Fit only one shunt. Square pad
marks pin 1. Physical silk uses short function names; full mappings are below
and on the schematic / PCB drawing layer.

| Jumper | Pins 1 / 2 / 3 | Normal default |
|---|---|---|
| JP3 | FPGA PWM / EN source / BENCH_EN | 1–2 |
| JP4 | FPGA DIR / PH source / BENCH_PH | 1–2 |
| JP5 | selected driver VDD / SLEEP source / BENCH_SLEEP | 1–2 |
| JP6 | Q1 collector / driver DRVOFF / BENCH_DRVOFF | 1–2 |
| JP7 | monitor PERMIT / Q1 base-resistor input / BENCH_PERMIT | 1–2 |
| JP8 | monitor 3V3 / driver VDD / bench 3V3 | 1–2 |
| JP9 | FPGA 3V3 / encoder-buffer VDD / bench 3V3 | 1–2 |
| JP10 | ITRIP / R13+RV1 network | CLOSED |
| JP11 | GND / MODE / 16k to GND | 1–2: PH/EN; OPEN: IN/IN; 2–3: independent |
| JP12 | GND / SR / 16k to GND | 1–2: fastest; 2–3: intermediate; OPEN: slowest |
| JP13 | 9.1k to GND / DIAG / 48k to GND | 1–2: normal latched-fault setting |
| JP14 | carrier nFAULT / monitor nFAULT | CLOSED |
| JP15 | raw carrier IPROPI / external ADC divider | CLOSED |
| JP16 | resistor-fed HIGH / BENCH_EN / GND | 2–3 LOW |
| JP17 | resistor-fed HIGH / BENCH_PH / GND | 2–3 LOW |
| JP18 | resistor-fed HIGH / BENCH_SLEEP / GND | 2–3 LOW |
| JP19 | resistor-fed HIGH / BENCH_DRVOFF / GND | 1–2 HIGH |
| JP20 | resistor-fed HIGH / BENCH_PERMIT / GND | 2–3 LOW |

The four unused CD4050 inputs are permanently grounded; their outputs are
unconnected. No spare-input shunts are required.

JP16–20 with no shunt accept an external signal at pin 2. Use a common ground
and 3.3 V signals. HIGH is static full-duty enable, not a speed control.
For PWM connect a signal generator with the corresponding level shunt removed.
The 1 kΩ resistors feed the manual HIGH choices; driver EN/PH retain their
own series resistors and pulldowns. SLEEP has a separate series resistor and
pulldown. No source selector shorts a normal controller output to a manual rail.

**JP6 BENCH bypasses the monitor and STOP return.** Prefer JP6 NORMAL and
JP7 BENCH to test through Q1 with the documented external STOP return intact.
Removing JP6 isolates Q1 and leaves the carrier-side 10k DRVOFF pull-up intact.
STOP_CHAIN is not directly tied to GND on this board. Existing series-chain
limitations remain; this revision does not make it a redundant safety circuit.

For standalone bench operation unplug J3/J4, use regulated 3.3 V at J6 and
select JP8/JP9 BENCH as required. JP8 does not power the INA226 or the monitor;
it powers carrier VDD only. Do not feed bench encoder power into an attached,
unpowered FPGA. Open JP14/15 when isolating the monitor-facing paths.

## Debug header J7

J7 is a **2x20 male header on 2.54 mm pitch**, accepting female probe leads.
The square pad is pin 1. All even pins are GND; pin 3 is also GND. Signal names
and odd pin numbers appear beside the header. **Do not fit shunts to J7.**
This is a custom debug pinout, not a standard GPIO or Raspberry Pi interface.

| J7 odd pin | Signal | Adjacent GND pin |
|---|---|---|
| 1 | ITRIP (carrier side of JP10) | 2 |
| 3 | GND | 4 |
| 5 | 12V_IN before R12 | 6 |
| 7 | VIN after R12 | 8 |
| 9 | VM | 10 |
| 11 | carrier VDD | 12 |
| 13 | SLEEP | 14 |
| 15 | DRVOFF | 16 |
| 17 | EN/PWM or IN1 | 18 |
| 19 | PH/DIR or IN2 | 20 |
| 21 | nFAULT (carrier side) | 22 |
| 23 | IPROPI raw | 24 |
| 25 | monitor PERMIT | 26 |
| 27 | Q1 base | 28 |
| 29 | Q1 collector | 30 |
| 31 | STOP_CHAIN (not GND) | 32 |
| 33 | IPROPI filtered ADC | 34 |
| 35 | encoder/local 5V | 36 |
| 37 | monitor-side nFAULT | 38 |
| 39 | encoder-buffer 3V3 | 40 |

VIN/VM are power rails and DRVOFF can approach 5 V. Use probes rated for the
signal voltage; do not connect a 3.3 V-only logic analyzer to those pins.

## Carrier configuration and power

C1 stays 220 µF / 25 V on VIN. C9 adds 470 µF / 35 V and C10 100 nF directly
across VM/GND. Capacitance, ESR, ripple rating and voltage margin need bench
transient validation. D1 upstream and D2 at VM are explicitly **DNP provisions**;
TVS selection/energy coordination is not yet qualified and must not be inferred
from their presence on the PCB. Motor branch protection remains upstream.

R13 is now explicitly FITTED at 6.8 kΩ, 1%. RV1 remains the 100 kΩ 25-turn part,
adjusted to approximately 2 kΩ. Measure 8–10 kΩ total with JP10 open and power
off before connecting it. This selects the lowest enabled ITRIP band (1.2 V,
approximately 4 A with stock IPROPI sensitivity), not continuous current control.
An open JP10 selects carrier default approximately 10 A. There is no ITRIP-to-GND
disable shunt. Intermediate resistor values outside specified bands are not
qualified settings. Current chopping still requires measurement.

PH/EN stays the normal mode. IN/IN uses the same two physical wires but requires
different controller waveforms: 00 brakes, 11 coasts, 10/01 drive opposite ways.
Zero PWM in PH/EN is braking, not coast. Use DRVOFF/SLEEP for shutdown. Independent
mode is bench-only; the normal DIAG setting has different semantics in that mode.
Relatch MODE/SR/DIAG through a deliberate sleep/wake sequence while inhibited.

DIAG 9.1k selects latched faults without off-state diagnostics or powered-off
braking in PH/EN and IN/IN. The 48k diagnostic selection enables off-state
diagnostics; interpret nFAULT using TI's diagnostic input sequences. Leaving
DIAG open is not the normal configuration. nFAULT HIGH is not proof of healthy
VM or carrier presence; opening JP14 can leave the monitor reading HIGH.

U3's onboard 0.1Ω shunt and I2C pull-ups must be removed as in rev A. Preserve
the external R12 Kelvin connections. Verify the received module's eight-pin order
and address straps before installing it upright.

## Review and bring-up gates

Latest reported readings remain VIN=12.3 V, VM≈2.5 V, VDD=3.3 V, PWM present,
nFAULT reportedly HIGH, no rotation, power-off VM/GND=OL. **Root cause remains
unconfirmed.** This PCB does not diagnose or repair the installed carrier.

Before fabrication/reliance: verify connector mating and socket/retainer heights,
carrier power-contact ratings, encoder load/regulator thermal margin, power copper
and ground-return capacity, clamp sizing, supply loss/backfeed behavior, and
STOP/HALT/permit fault propagation. Physical chopping and coast tests remain open.
Calibration remains **249 decoded counts per gearbox-output revolution**.

## Regeneration and verification

Requires KiCad 10 (`kicad-cli`, Python `pcbnew`), Java/Freerouting 2.5.0 and
`ortools` for a new packing search. Use a Python environment that exposes pcbnew.

```sh
python3 tools/gen_schematic.py
kicad-cli sch export netlist --format kicadxml -o netlist.xml motor-board.kicad_sch
python3 tools/check_parity.py
kicad-cli sch erc --format json -o reports/erc.json motor-board.kicad_sch
python3 tools/gen_pcb.py --reuse  # preserve reviewed placement.json
python3 tools/route_board.py preroute
python3 tools/route_board.py dsn
python3 tools/route_board.py route
python3 tools/route_board.py finish
python3 tools/label_board.py
python3 tools/finish_checks.py
python3 tools/service_legend.py
kicad-cli pcb drc --refill-zones --save-board --format json -o reports/drc.json motor-board.kicad_pcb
```

The generator/autorouter commands regenerate a starting layout, not a bit-identical
finished PCB. The delivered native PCB is the review source of truth. Native DRC
and targeted routing/ground-stitch completion are required after regeneration;
`finish_checks.py` and `complete_routes.py` assist this process. The four-layer alternative is generated with `four_layer_ground.py` using an
explicit alternative board path; the primary board remains two-layer.
Do not replace the reviewed PCB with an unchecked autorouter result.

Sources: [Pololu #5238](https://www.pololu.com/product/5238),
[TI DRV8263-Q1 Rev A](https://www.ti.com/lit/ds/symlink/drv8263-q1.pdf),
[Ohmite 10 series](https://www.ohmite.com/10-series/),
[Phoenix screw plug 1757019](https://www.phoenixcontact.com/en-us/products/pcb-plug-mstb-25-2-st-508-1757019).
