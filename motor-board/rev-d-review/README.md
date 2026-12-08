# Motor board Rev D — simplified engineering review

Fabrication exports prepared 2026-12-06: [Gerber ZIP packages and order settings](../../fabrication/2026-12-06/README.md).
Native checks pass; hardware and assembly qualification remains pending.

2026-12-06. Primary: two layers, 2 oz copper per side. Four-layer alternative is
in `four-layer-option/`. Earlier revisions are preserved. Fabrication exports are linked above; the engineering qualification items below remain open.

Open [motor-board.kicad_pro](motor-board.kicad_pro) and the
[root schematic](motor-board.kicad_sch). Start visual review with the
[assembly preview](exports/pcb-assembly.png).

## Size and placement

Both options are **100 x 83 mm**, with outline (20,20) to (120,103).
M4 holes retain 4.3 mm drills. Top holes remain (26,25.5)/(114,25.5);
bottom holes are (26,97.5)/(114,97.5), giving 88 x 72 mm mounting spans.

The previous 83 mm four-layer layout has been restored at the user's request,
including the increased clearances and U4 pin 2/3 routing corrections. The
75 mm trial is no longer the active design. The two-layer PCB is unchanged.

J3 and J4 retain the original exact footprint positions, rotations and pin
numbering: J3=(115.8,61.1), J4=(115.8,32.6), both 0 degrees.
R12 retains the original Ohmite 13FR005E footprint and 33.30 mm measuring span;
it is rotated 90 degrees beside J1/carrier VIN. The main supply and motor paths
are manually routed first and locked. Signal routing follows around them. The locked VIN_RAW and BUS12 main traces
total approximately 31 mm, excluding R12 itself and auxiliary branches.

U3 is an upright INA226 module in a female socket with a right-angle module
header. U1 is removable on socket headers. Verify current ratings, exposed probe
access, module heights, retention and the actual INA226 pin order. A socket alone
does not expose an installed module's pins for probing.

## Carrier-mounted capacitor — updated from the supplied photograph

C9 is **on the removable Pololu carrier**, soldered directly to its dedicated
VM/GND capacitor holes. It has no motherboard footprint. It remains in the
schematic and assembly BOM, marked excluded from motherboard placement.

The intended installation is horizontal, extending beyond the VM end of the
carrier, as shown in the supplied
[Pololu photograph](https://a.pololu-files.com/picture/0J13956.1200.jpg?3342e9ab1b6b93e3fb25afecbaec86f7).
This replaces the initial upright-body assumption. Nearby R8/R15, C1 and the
resistors beneath the extension were repositioned to clear it.

Provision: **470 uF / 35 V**, maximum proposed body **10 mm diameter x 16 mm
length**, with short bent leads and independent mechanical support. The drawing
layer shows the nominal horizontal body at x51.25..61.25, y64..80, with a 0.5 mm
assembly margin. These are a placement allowance, not measured dimensions from
the photograph. Verify the chosen part's ESR, ripple rating, lead spacing,
lead bend, body height and retention on the actual carrier before fabrication.
Do not support a vibrating capacitor solely by its leads.

C1 remains 220 uF/25 V upstream. C10 was removed because the carrier already has
local ceramic bypassing. No additional motherboard pad/socket connection carries
C9 ripple current. The motherboard VM connection is now a probe branch only.

Power path: J1 -> R12 -> carrier VIN -> carrier reverse-polarity protection ->
VM -> H-bridge. VM is the actual bridge supply, not a logic input or a second
supply that must normally be injected. Do not bypass the input protection by
strapping VIN to VM.

## What was simplified

Rev C had 70 schematic components. Rev D has **54**, including off-board C9:
**53 motherboard components**, plus four mounting holes. The bench adapter is a
separate reusable fixture; its switches/resistors are not in this count.

- J7 reduced from 2x20 to 2x6. J8 adds four rail probes; J9 adds STOP/GND beside Q1.
- Five onboard manual-level selectors and their five HIGH-feed resistors removed.
- Independent-half-bridge, alternate slew-rate and alternate DIAG selectors removed.
- SR fixed to GND (fast). DIAG fixed through R5=9.1k, normal latched-fault setting.
- PH/EN versus IN/IN retained as a simple MODE shunt.
- Unqualified D1/D2 TVS footprints removed. **No TVS clamp protection is claimed.**
- R13/RV1 and the ITRIP floating option retained for characterization.
- Q1 isolation, monitor fault/IPROPI isolation, separate driver/encoder supply
  selectors, and input series/pulldown resistors retained.

No change to the motor carrier, R12, regulator, encoder buffer, or current-monitor
architecture. INA226 measures upstream supply current; IPROPI gives driver-current
information during valid sensing intervals; ITRIP provides fast current limiting.
They are not interchangeable measurements.

## Headers and defaults

J1: regulated 12 V, GND; 5.08 mm screw terminal, proposed Phoenix 1715721.
J2: M0/OUT1, M1/OUT2; removable 5.08 mm screw plug, proposed header 1757242 and
mate 1757019. Verify mating drawings/contact ratings. Unplug only with drive
inhibited and the motor stopped; neither output is GND.
J5: +5 V, GND, QA, QB; encoder connections stay attached when J2 is removed.
J6: regulated BENCH_3V3, GND; **3.3 V only**.

| Jumper | Function | Normal default |
|---|---|---|
| JP3 | PWM/EN source: 1 FPGA / 2 common / 3 bench | 1-2 |
| JP4 | DIR/PH source: 1 FPGA / 2 common / 3 bench | 1-2 |
| JP5 | SLEEP: 1 selected VDD / 2 common / 3 bench | 1-2 |
| JP6 | Q1 collector / driver DRVOFF; two-pin isolation | CLOSED |
| JP7 | PERMIT: 1 monitor / 2 common / 3 bench | 1-2 |
| JP8 | Driver VDD: 1 monitor 3V3 / 2 common / 3 bench 3V3 | 1-2 |
| JP9 | Buffer VDD: 1 FPGA 3V3 / 2 common / 3 bench 3V3 | 1-2 |
| JP10 | ITRIP / resistor network | CLOSED; OPEN floats ITRIP |
| JP11 | GND / MODE | CLOSED PH/EN; OPEN IN/IN |
| JP14 | Carrier nFAULT / monitor nFAULT | CLOSED |
| JP15 | Carrier IPROPI / ADC divider | CLOSED |

**Eleven shunts** in normal configuration. Square pad marks pin 1. One shunt per
three-pin selector. Relatch MODE through sleep/wake while drive is inhibited.
JP10 open selects the carrier's approximately 10 A default; it is not a low-current
safe setting. R13=6.8k plus RV1 approximately 2k selects the 8-10k configuration
band, nominally approximately 4 A with stock IPROPI scaling. Measure resistance
with power removed and the carrier isolated; verify actual current chopping.
RV1 remains the original 100k trimmer, not a new 2k part.

J7 odd signals: **1 EN/PWM, 3 PH/DIR, 5 SLEEP, 7 DRVOFF, 9 nFAULT, 11 IPROPI**.
All six even pins are GND. These probes are on the driver side of series resistors.
J8 pins: **1 VIN (after R12), 2 VM, 3 VDD, 4 GND**.
J9 pins: **1 STOP return, 2 GND**. Do not fit shunts to J7/J8/J9.
DRVOFF can approach 5 V; VIN/VM are motor-power rails. Use rated probes.

ITRIP is accessible at JP10 pin1; PERMIT at JP7 pin1; Q1 collector at JP6 pin1.
Specify extended exposed male pins/test tails so fitted shunts do not prevent
access. Q1 base remains available at its widened lead pad; no separate base probe
bank is added. INA226 SDA/SCL/ALERT are also available at J4. Preserve clear
physical access to the upright module and its solder/header tails.

## Standalone operation and fault propagation

[BENCH-ADAPTER.txt](BENCH-ADAPTER.txt) specifies the reusable four-switch fixture,
resistor-fed HIGH choices, generator connections, defaults and STOP return. It
operates without an FPGA/Zynq. This is a buildable wiring/perfboard specification,
not a separately routed adapter PCB.

Open JP6 isolates Q1 and leaves the carrier DRVOFF pull-up in place. An external
LOW at JP6 pin2 bypasses both monitor and STOP; keep that override disconnected
for normal tests. Prefer external PERMIT via JP7 with JP6 CLOSED, exercising Q1
and the external normally-closed STOP return. The existing daisy-chain STOP
limitations remain; this revision does not claim redundant hardware shutdown.

Opening JP14 can leave the monitor reading nFAULT HIGH. A missing or unpowered
carrier can also appear healthy through pullups. nFAULT HIGH alone proves neither
carrier presence nor healthy VM. Source selectors do not merge controller rails.
Standalone bench power is used with controller harnesses disconnected.

INA226 VBUS remains on SNS_LO, upstream of the carrier protection. Moving it to
VM is deferred until the actual breakout's independent VBUS access is checked;
that change would alter telemetry/power-register interpretation. Remove the
module's 0.1-ohm shunt and I2C pullups as in the earlier design. Check I2C address.

## Continuous-current design requirement

The design target for both variants is **3.5 A continuous motor current**,
superseding the earlier 10 A continuous discussion. The carrier's approximately
10 A default chopping threshold is a transient limit, not a continuous rating.
Pololu qualifies its approximately 3.5 A capability by supply voltage, PWM
frequency, slew rate and ambient conditions; SR remains grounded for fast slew.

Retain the existing 2 oz outer copper and 2–2.5 mm main power routes. No board
expansion or 5–6 mm routing is required by this target. The locked VIN_RAW, BUS12,
OUT1, OUT2 and ground trunks were checked in both variants: minimum 2 mm width
and no vias in those trunks. Narrow sensing/probe branches do not carry motor
current. Keep both contacts of each carrier power pair populated and connected.
Four layers remain an optional grounding/routing improvement, not a requirement
for this current target or a way to increase the carrier's continuous rating.

`tools/current_path_review.py` records nominal 70 µm copper resistance estimates
in each variant's `reports/current-path-review.json`. Summed trunk losses at
3.5 A are approximately 0.19 W before parallel pours; unchanged R12 dissipates
approximately 0.061 W (17.5 mV drop). These estimates exclude pad constrictions,
contacts, solder joints and the carrier, and are not a thermal simulation.

Assembly requirement: use specified, rated mating power headers/sockets, not
unrated generic socket strips. Select a mated system rated for at least 3.5 A
per power contact at the intended ambient and simultaneous-contact loading;
this avoids relying on ideal current sharing between paired contacts. Exact
socket selection and derating remain release items. Terminal blocks, removable
motor plug, wiring and fuse must also support the continuous target.

Retain the nominal approximately 4 A ITRIP setting as the starting configuration;
verify actual chopping threshold and PWM ripple under a 3.5 A load. Do not treat
JP10 open (approximately 10 A threshold) as a normal continuous-current setting.
Acceptance testing must measure motor RMS current, temperatures at the carrier,
sockets, terminal blocks, R12 and copper constrictions at thermal equilibrium,
at the intended worst-case ambient, supply and PWM settings. Require no thermal
shutdown, unwanted current limiting or component temperature/rating violations.
Separately qualify startup, stall handling, stopping and regeneration. Hardware
qualification is pending; native ERC/DRC does not establish a current rating.

## Copper options and validation

Two-layer primary: 2 oz on both outer layers, nominal 1.6 mm board. Four-layer
alternative: 2 oz outer / 1 oz internal ground planes, nominal 1.6 mm. Both retain
the same circuit, placement, outline and non-ground routing. The alternative
retains the manually routed main ground trunk and replaces ordinary ground traces
with plane connectivity. Fabricator dielectric dimensions remain a proposal.

Logic/supply/ground trace clearance: 0.4 mm (increased from 0.3 mm).
Outer copper-pour clearance: 0.5 mm (increased from 0.3 mm). Motor-rail/output clearance: 0.5 mm, including the VM
probe branch. R12 retains its original 0.2 mm local Kelvin-pad exception. Main
locked supply routes are 2.5 mm with 2 mm carrier-pad joining; motor routes are
2-2.5 mm. Narrower branches serve sensing/auxiliary loads. The VM trace is not a
motor-current feed. Minimum signal track width is 0.2 mm. Confirm 2 oz fabrication
capability and qualify the intended current thermally; extra copper/layers do not
establish a current rating.

The spacing update reroutes auxiliary and signal nets at the larger clearance;
main locked power trunks retain their widths and positions. No component or pad
relocation was needed. Fixed mating pitches and R12 geometry remain unchanged.
Native DRC exposed starved ground thermals after rerouting; R27/J3.6 use solid
connections in both options, and R26 uses a solid connection in the four-layer
option. These connections need appropriate soldering heat during assembly.

A subsequent cleanup pass (`tools/cleanup_routes.py`) simplifies unbranched,
same-width routes into straight and 45-degree segments while preserving locked
power copper, pad/via junctions, component placement and clearance rules. The
two-layer pass removed 77 segments and about 8.92 mm of aggregate track length
across 31 simplifications. The four-layer option uses the same cleaned non-ground
routing; ordinary ground tracks remain replaced by planes. Details are in
`reports/route-cleanup.json`. Remaining jogs accommodate obstacles, junctions or
width transitions; this is not a claim of globally optimal routing. Both layouts
were refilled and passed native DRC/parity after cleanup.

Native ERC/DRC, schematic parity, mechanical assertions and BOM are in `reports/`
and `four-layer-option/reports/`. Both variants pass native DRC with zero violations, zero unconnected items and
zero schematic-parity issues; the shared schematic passes ERC with zero violations.
The circuit-intent comparison verifies 49 nets, 173 connected pins and six NC pins.
Mechanical, capacitor-envelope, probe-map and bypass-proximity checks pass.
Final results and file hashes are recorded in validation.json.
The native PCB is the review source of truth. Generators plus autorouting produce
a starting layout; targeted completion, zone refill and native DRC are required.
`placement.json` preserves the reviewed manual refinements. Use --reuse when
regenerating placement. `export_review.py` exports both alternatives and schematics.

Still open: transient/clamp/fuse coordination with the real supply, carrier and
socket power ratings, regulator/encoder current, capacitor fit/ripple/retention,
INA226 module assembly, current chopping, supply loss/backfeed and STOP/HALT tests.
The reported VIN=12.3 V, VM~2.5 V failure remains **unconfirmed**. No successful
hardware test is inferred from these files. Calibration stays 249 decoded counts
per gearbox-output revolution.

Sources: [Pololu 5238](https://www.pololu.com/product/5238),
[carrier schematic](https://a.pololu-files.com/picture/0J13947.1200.png),
[TI DRV8263-Q1](https://www.ti.com/lit/ds/symlink/drv8263-q1.pdf).

U4 pad 2 follow-up: removed the remaining QA_3V3 jog caused by mixed-width
segments on both variants. Nine segments became a 45-degree exit and straight
0.3 mm run; native DRC/connectivity/parity pass with the existing clearance rules.

U4 pad 3 follow-up: replaced the QA_5 backtracking jog and square corner with
three 0.3 mm segments and 45-degree bends on both variants. Native
DRC/connectivity/parity pass with unchanged clearance rules.

