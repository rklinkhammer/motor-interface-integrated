> **Earlier proposed assembly, not confirmed installed.** See the [current reported power wiring](../README.md).
> The current system uses a shared regulated 12 V distribution for motors and logic.

# Power-distro breadboard build

This layout separates the **solderless comparator/reference breadboard** from the
**soldered gate driver and wired power assembly**. This is the motor-bus child circuit; the complete battery wiring is in
[the root schematic](../exports/power-distro.svg). No motor or monitor PCB changes are required.

- [Control layout](control-layout.svg) / [PNG](control-layout.png)
- [Wired power assembly](power-assembly.svg) / [PNG](power-assembly.png)
- [Exact component hole locations](placement.csv)
- [Exact jumper locations](jumpers.csv)
- [Offboard connections from KiCad](offboard-connections.csv)
- [Breadboard parts](breadboard-bom.csv)

## Board orientation and assembly

Use the first 30 numbered rows of a conventional 830-contact breadboard, viewed
from above with row 1 at the top and columns a–j left-to-right. Each a–e row is
connected; each f–j row is separately connected. Confirm this with an ohmmeter.
The side power rails are unused, so their split/continuous construction is irrelevant.

1. Place U2 LM393P across the center trench: notch toward row 1, pin 1 at e18,
   pins 2/3/4 at e19/e20/e21, pins 5/6/7/8 at f21/f20/f19/f18.
2. Install U3 TL431BCLP with pin 1 at e8, pin 2 at e9, pin 3 at e10. Use a clearly
   numbered TO-92 adapter or carefully formed/insulated leads. The drawing shows
   electrical landing points, not a TO-92 body orientation. TL431 variants/package
   pinouts differ; use this exact part/package and verify numbered pins. Pin 1 is
   REF, pin 2 ANODE/GND, pin 3 CATHODE. Do not substitute TL432 by appearance.
3. Install the specified axial R1–R5 and radial C6 at the holes in placement.csv. R1 43.2k and R3 432k must not be interchanged.
4. Fit W01–W13 from jumpers.csv. Colored lines in the drawing can cross without
   electrical connection. There is only one physical lead in each occupied hole.
   Route insulated jumpers above/around component bodies; don't trap uninsulated
   component leads against another node. U2 pin 7 at f19 stays unconnected.
5. Attach the four low-current boundary wires:

| Port | Hole | Net | Offboard connection |
|---|---|---|---|
| P1 | a1 | +5V_CLAMP | U1 pin 3 |
| P2 | c30 | GND | Quiet/Kelvin return at Q1 source/control ground |
| P3 | b15 | MOTOR_BUS | Sense lead from the downstream motor bus |
| P4 | d18 | CLAMP_CMD | U4 TC4420 pin 2 |

P1–P4 are layout cable identifiers, not added connectors or schematic test points.
No MOSFET drain/source current, motor current, capacitor charging current or brake
resistor current may pass through these breadboard contacts.

## Soldered gate-driver assembly

U1, U4, C1–C5, C7, R6, R7 and Q1 remain on a small **isolated-pad perfboard or
point-to-point soldered assembly** immediately beside the power distribution.
This is not stripboard with assumed continuous copper. Use the exact pin map in
power-assembly.svg and offboard-connections.csv. Those files specify electrical
connections, not a routed perfboard drill pattern.

- U4 TC4420CPA notch up: left pins top-to-bottom 1,2,3,4; right top-to-bottom
  8,7,6,5. Connect **both** VDD pins, both GND pins and both output pins.
- C3/C4/C5/C7 supply decoupling goes at U4; C5's positive terminal is +5V.
  C1 is at U1 input, C2 at U1 output. Form short connections, not long jumpers.
- U4 outputs connect through R6 10ohm at Q1 gate; R7 10k goes directly from Q1
  gate to source. Aim for a gate/return loop only a few centimetres long. Keep
  the driver return separate from motor current until the Q1-source star point.
- Do not put Q1's high-current pins through ordinary perfboard tracks. Use heavy
  soldered leads/busbars and proper strain relief. D2 goes close to the drain/bus.
- Keep heatsink tabs electrically separated: Q1 tab is DUMP_DRAIN, D1 tab is
  BLOCKED12, D2 tab is MOTOR_BUS, U1 tab is GND. A common bare heatsink shorts
  these nets. Use separate sinks or rated insulating pads and shoulder washers.
- The original Phoenix PCB terminal blocks need a properly supported soldered
  carrier; don't plug them into a solderless board. Rated screw barriers or
  insulated crimp terminals can serve the same harness functions.

The power-assembly diagram retains SW1 RUN, SW2 PRECHARGE, R8, four fuses, all
three bulk capacitors, R11 bleed resistor and both chassis brake resistors. Follow
[the main README](../README.md) for current ratings, heatsinks, fuse coordination,
precharge voltage checks and the staged one-motor-at-a-time startup procedure.

## Initial checks

With all power removed, check continuity of each CSV net and confirm no bridge
between the center-trench halves except intended jumpers. Verify 5V and GND are
not shorted. Confirm U2.2/U3.1/U3.3 are joined and U2.3 is the divider midpoint.

For an isolated comparator test, disconnect P1 from U1 and P4 from U4, power P1
from a current-limited regulated 5V source, and connect its negative to P2. Apply
a separately current-limited adjustable sense voltage to P3 with the same ground.
Sweep approximately 12–14V while observing P4: nominally it goes high near 13.50V
and low near 13.03V. Do not apply 12V to P1. Do not backfeed U1 from the independent
5V source; reconnect the normal supply only after this test is powered off.

Then test the soldered driver/clamp with a limited-energy source and actual dump
resistors, following the main README. Scope gate, drain and bus voltage before
progressing to motors. A passing breadboard comparator test does not establish
clamp transient capability. Transfer the comparator section to soldered perfboard
before relying on it for loaded motor tests; loose breadboard contacts are unsuitable
as the final prototype protection connection.

## Validation and regeneration

From power-distro:

```sh
python3 tools/breadboard.py
```

The generator exports a fresh KiCad XML netlist, checks one lead per hole,
models each five-hole strip and all 13 jumpers, and verifies exact connectivity
against the circuit for all 23 mapped component pins plus four cable boundaries.
It checks that unused U2.7 remains isolated. See validation.json for the schematic
hash. This validates the solderless electrical map, not physical lead forming,
contact quality, parasitics or soldered power construction. No hardware test is
claimed. The SVGs are reproducible vector drawings, not photographic placement.

Pin references: [Microchip TC4420](https://ww1.microchip.com/downloads/en/DeviceDoc/21419D.pdf),
[TI TL431](https://www.ti.com/lit/ds/symlink/tl431.pdf), and the component references
in the main README. Use manufacturer package drawings when orienting actual parts.
