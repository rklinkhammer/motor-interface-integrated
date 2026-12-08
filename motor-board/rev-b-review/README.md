# Motor board rev B — engineering review

2026-12-06. Separate review revision; the rev A schematic, PCB, generators,
panels and fabrication packages are unchanged. This is not a fabrication release.

Open `motor-board.kicad_pro`, then the root schematic and PCB. The schematic
has five functional child sheets. `exports/` contains readable SVG previews;
`reports/` contains ERC, routing, mechanical and DRC evidence.

## Validation

Native KiCad 10 checks on the delivered revision: **ERC 0 violations; PCB DRC
0 violations, 0 unconnected items, and 0 schematic-parity issues**. The intent
comparison verifies 60 nets, 240 connected pins and 6 intentionally unconnected
pins. Mechanical checks verify all original mounting holes, the 75 mm width,
20 signal/ground probe headers, wide Q1 spacing, and unchanged R12.
See `reports/validation.json` and `reports/review-checks.json`.

The assembly, top/bottom copper, and ground-plane previews are in `exports/`.
Bottom artwork is viewed through the board from the top; its silk is mirrored
as required for fabrication. Service pinouts are also printed on the underside.

## Mechanical and copper constraints

- Review outline: **140 × 75 mm**, from (20,20) to (160,95) in KiCad coordinates.
  Only the long/X dimension grows, on the right. Width remains 75 mm.
- All original 4.3 mm mounting holes retain their exact coordinates:
  H1=(26,25.5), H2=(114,25.5), H3=(26,89.5), H4=(114,89.5).
  The hole pattern remains 88 × 64 mm; it is deliberately not recentered.
- The service-space packing model rejected 100 and 110 mm. The 120 and 130 mm
  searches timed out without a solution; **140 mm is not proven minimal**.
  Further compaction would require another placement and routing pass.
- Four copper layers: **70 µm nominal / 2 oz outer layers**, **35 µm / 1 oz
  internal GND planes**, 1.6 mm nominal total stackup. The two-layer routing
  left ground islands; internal planes provide continuity without reducing
  separation or further increasing the outline. Confirm the proposed
  0.20 / 0.97 / 0.20 mm dielectric stack with the fabricator.
  General clearance 0.5 mm. R12 retains its existing 0.2 mm local pad
  clearance exception for the Kelvin footprint. A 1 mm power separation remains a preferred
  target, not a blanket guarantee at connector/carrier pins. Check final DRC
  and the power-route report for actual routing dimensions.
- R12 is unchanged: Ohmite 13FR005E, 5 mΩ / 3 W, 33.30 mm measuring span,
  original Kelvin-pad footprint. Do not shorten its leads or change the
  measurement geometry without recalibration.
- Q1 uses the wide TO-92 footprint: 2.54 mm adjacent lead spacing,
  5.08 mm outer span, 0.8 mm drills. Verify the received 2N3904 E/B/C order.
- U3 is an **upright INA226 module in a vertical female socket**, using an
  appropriate right-angle male header on the module. A 23.78 × 7 mm planar
  module/retainer envelope is reserved. Actual module height, component
  protrusion, right-angle header fit and a nonconductive retention bracket
  remain physical-fit checks. Do not install the module horizontally over
  the resistor field.
- U1 remains removable on socket headers with its existing M2 support holes.
  Verify socket current ratings and standoff height against the installed
  carrier. Keep all power-row pairs populated.

## Copper tradeoff

2 oz outer copper lowers resistance and spreads heat, but increases etching and
soldering demands; it cannot compensate for inadequate clearance, a narrow
neck, or disconnected ground. The review keeps 0.5 mm general separation and
uses short 1.3–2 mm VM bulk connections. The internal planes cost more than a
two-layer board but give logic and motor returns continuous copper; the heavy
motor loop remains in the carrier/power-connector region. Kelvin sense traces
stay distinct from the shunt current path. Trace, via, socket, and connector
current ratings still require load/temperature verification. Check the
fabricator supports the 0.2 mm minimum signal tracks with 2 oz outer copper.

Thermal relief is retained where feasible for hand soldering; power-ground pads
and individually identified starved thermals use solid connections. Heavy copper
and solid pads will require more soldering heat. Neither heavier copper nor
extra layers establishes the cause of the old carrier failure.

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

## Probe headers

All test points are **0.1-inch 1×2 male headers**, not clip loops. Pin 1 is
the named signal; pin 2 is GND. TP2 is GND/GND. They accept female probe leads.

| Ref | Signal | Ref | Signal |
|---|---|---|---|
| TP1 | ITRIP, carrier side of JP10 | TP11 | nFAULT, carrier side |
| TP2 | GND | TP12 | IPROPI, raw |
| TP3 | 12V_IN, before R12 | TP13 | monitor PERMIT |
| TP4 | VIN, after R12 | TP14 | Q1 base |
| TP5 | VM, after carrier reverse protection | TP15 | Q1 collector |
| TP6 | selected carrier VDD | TP16 | STOP_CHAIN — **not GND** |
| TP7 | SLEEP at carrier | TP17 | filtered IPROPI ADC signal |
| TP8 | DRVOFF at carrier | TP18 | encoder/local 5 V |
| TP9 | EN/IN1 at carrier | TP19 | monitor-side nFAULT |
| TP10 | PH/IN2 at carrier | TP20 | selected encoder-buffer 3.3 V |

DRVOFF can be near 5 V; VIN/VM are power rails. A header does not make these
signals suitable for a 3.3 V-only logic analyzer. Use voltage-appropriate probes.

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
python3 tools/four_layer_ground.py
python3 tools/finish_checks.py
python3 tools/service_legend.py
kicad-cli pcb drc --refill-zones --save-board --format json -o reports/drc.json motor-board.kicad_pcb
```

The generator/autorouter commands regenerate a starting layout, not a bit-identical
finished PCB. The delivered native PCB is the review source of truth. Native DRC
and targeted routing/ground-stitch completion are required after regeneration;
`finish_checks.py` and `complete_routes.py` assist this process. The ground
stitch/bridge tools record the two-layer exploration; the delivered four-layer
board uses `four_layer_ground.py` instead.
Do not replace the reviewed PCB with an unchecked autorouter result.

Sources: [Pololu #5238](https://www.pololu.com/product/5238),
[TI DRV8263-Q1 Rev A](https://www.ti.com/lit/ds/symlink/drv8263-q1.pdf),
[Ohmite 10 series](https://www.ohmite.com/10-series/),
[Phoenix screw plug 1757019](https://www.phoenixcontact.com/en-us/products/pcb-plug-mstb-25-2-st-508-1757019).
