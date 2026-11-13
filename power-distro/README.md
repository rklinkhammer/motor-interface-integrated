# Power-distro — complete battery distribution, revision B

This KiCad project connects **two series-connected 2S LiPo packs (4S total)** to the
three existing board types: **Zybo Z7-20, one monitor, and four motor boards**.
It reuses their onboard power and protection circuitry. The previous clamp-only
revision is retained in `archive/rev-a-clamp-only/` for reference.

Open [power-distrkicao.kicad_pro](power-distro.kicad_pro). The root schematic is the
complete system; its child sheet contains the motor-bus surge circuit.

- [Complete system drawing](exports/power-distro.svg)
- [Root schematic](power-distro.kicad_sch) and [motor-bus schematic](motor-bus.kicad_sch)
- [New-parts BOM](bom.csv) and [system inventory, including existing boards](system-bom.csv)
- [Motor-bus circuit details and sizing](motor-bus.md)
- [Breadboard/control and wired power assembly](breadboard/BUILD.md)

This is a prototype schematic and wiring design, not a routed PCB. All newly
assembled discrete components are **through-hole**, with wired/chassis fuses,
switches and power resistors. No surface-mount soldering or adapters are required.
The two DC/DC converters are purchased, assembled modules with wire/screw or
through-hole connections; their internal components may be surface mount.
Existing assembled boards are unchanged. Converter models, main/input fuse values,
heatsinks and cable sizes remain selection items; the BOM marks them accordingly.

## Existing capabilities used

| Board | Already provided | Distribution provides |
|---|---|---|
| Monitor | Raw-battery sensing; RECOM 5V/500mA supply; ESP32 3V3; watchdog, ARM/STOP and permit circuitry | Fused raw battery and the two existing pack-sense connections |
| Each motor board | L7805 encoder supply; INA226/shunt; ITRIP; DRVOFF/STOP; local 220uF bulk capacitor and TVS provision | Fused regulated motor supply plus original monitor/FPGA harnesses |
| Zybo | Onboard regulators, power switch SW4, maintenance switch SW0 | Separate regulated 5V supply at J17 |

The monitor's 500mA 5V regulator does **not** supply the Zybo. No second encoder
regulator, monitor regulator, battery ADC or permit controller is added.
The shared motor clamp still needs its own local 5V regulator so it operates from
energy on the motor bus when the upstream source is disconnected.

## Battery and supply wiring

```text
Pack A negative ------------------------------------------ common power return
Pack A positive -------- Pack B negative   (series midpoint)
Pack B positive -- F101 -- SW101 MASTER --+-- F102 --> monitor J1.1
                                         +-- F103 --> PS102 5V --> Zybo J17 center
                                         +-- F104 --> PS101 12V --> motor-bus sheet

Motor-bus sheet: reverse blocking --> RUN / PRECHARGE --> capacitor + brake clamp
                                                       +-- F1 --> motor 0 J1.1
                                                       +-- F2 --> motor 1 J1.1
                                                       +-- F3 --> motor 2 J1.1
                                                       +-- F4 --> motor 3 J1.1
```

Use the packs' **main power leads** for the series joint. Separate substantial
returns connect converters, monitor J1.2, Zybo J17 shell and every motor J1.2 to
the common power return. Motor current must not flow through signal-harness grounds.

| Destination | Source / connection |
|---|---|
| Monitor J1.1 / J1.2 | F102 raw switched battery / common GND |
| Monitor J10.3 | Pack A positive / series midpoint |
| Monitor J11.3 | Pack B positive / full pack positive |
| Monitor J10/J11 pins 1,2 | **No connection**, as in the existing monitor netlist |
| Zybo J17 center / shell | PS102 regulated 5V / GND; set JP6 to WALL |
| Motor boards J1.1 / J1.2 | Individual fused motor-bus outputs / power return |
| Motor boards J4.1 | Monitor 3V3 through existing MON harness |
| Motor boards J3.1 | FPGA 3V3 through existing FPGA harness |

Keep monitor 3V3 and FPGA 3V3 separate. Keep all existing signal and STOP-chain
connections; this drawing shows their power interfaces, not a replacement signal
harness. A101–A106 and PS101/PS102 pin numbers identify the named interfaces in
this schematic; they are not new PCB connector reference numbers or assumed
vendor-module pinouts. Match the printed connector names on the existing boards.

Pack-sense wires remain battery-live when SW101 is off. This switch is not full
battery isolation; unplug the packs for servicing. USB can also keep logic powered.
Monitor voltage checks remain supervisory: this design adds no automatic battery
cutoff, BMS or charger.

## Converter and surge requirements

PS102 supplies **5V, at least 3A**, accepts the entire chosen 4S operating range,
and feeds only the Zybo supply input. Verify output before connecting J17.

PS101 targets **12V / 20A aggregate**, subject to the actual motors and thermal
limits. Use buck-boost if 12V regulation is required near the low end of the pack
range. Input current includes conversion losses and can exceed output current:
size F104 and the upstream wiring from the selected module's input specification,
not merely its advertised 20A output. F102 1A, F103 3A and motor F1–F4 5A are
provisional and must be checked against inrush and cable/connector ratings.

The motor child sheet retains reverse-current blocking, precharge, a 14,100uF
capacitor bank and a switched 1.5ohm braking load. These handle shared bus energy;
they do not replace motor-board ITRIP or the monitor's STOP/permit functions.
Existing board capacitors stay installed; verify whether local TVS parts are fitted.
The idealized model absorbs the tested 8A regenerative pulse but **not 12A**;
real parasitics, clamp temperature and converter behavior still require measurement.
See [motor-bus.md](motor-bus.md) for calculations and component mounting.

## Switches and staged startup

| Switch | Function |
|---|---|
| SW101 | Added master battery feed disconnect |
| SW1 | Added maintained motor-bus RUN switch, child sheet |
| SW2 | Added momentary PRECHARGE through R8, child sheet |
| SW102 | Existing normally-open ARM button, monitor J8.1 to J8.2 |
| SW103 | Existing normally-closed STOP button, monitor J9.1 to J9.2; preserve STOP chain |
| Zybo SW4 | Existing Zybo power switch |
| Zybo SW0 | Existing maintenance inhibit; not a power disconnect |

1. Keep motors inhibited, SW1 open and SW2 released. Close SW101 and power the
   Zybo with SW4. Check raw battery, monitor supply and Zybo 5V before proceeding.
2. Confirm monitor/STOP/HB operation with the existing firmware procedure.
3. Hold SW2 for at least 2 seconds; measure motor bus within 1V of BLOCKED12.
   Close SW1, then release SW2. Do not operate motors through the precharge resistor.
4. Enable and command motors individually, checking bus droop and input current.
   This is an operator sequence; no automatic startup sequencer is added.
5. Inhibit and stop wheels before opening SW1/SW101. Keep the clamp attached to
   the motor bus; allow discharge and measure voltage before handling.

## Regeneration and validation

From this directory:

```sh
python3 tools/system.py
python3 tools/validate.py
python3 tools/breadboard.py
kicad-cli sch export svg -o exports power-distro.kicad_sch
```

The generator writes the complete hierarchy, THT circuit and BOMs. Imported source
files under `tools/imported-*` retain capture provenance; they are not assembly
instructions. `circuit-intent.json` is the effective THT motor-bus circuit and
`system-intent.json` is the battery/interface mapping.

Validation: **zero KiCad ERC violations**; exported-netlist checks cover battery
series wiring, raw pack sense, independent voltage rails, both 3V3 harnesses and
all four fused motor outputs. Used discrete footprints are checked for THT rather
than 0805/SMD. Breadboard continuity checks also pass. These checks do not establish
thermal, surge or hardware performance; no hardware test is claimed for this assembly.
