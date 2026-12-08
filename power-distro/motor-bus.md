> **Earlier proposed assembly, not confirmed installed.** See the [current reported power wiring](README.md).
> The current system uses a shared regulated 12 V distribution for motors and logic.

# Motor-bus surge subassembly — revision B

Created 2026-11-11 for the four assembled motor boards. This is an editable
KiCad circuit and BOM, with an external harness, chassis resistors and capacitor.
It is **not a routed PCB or a manufacturing release**. Existing motor/monitor
boards, firmware, STOP chain and ARM/HB contracts are unchanged.

Open `motor-bus.kicad_sch` through the root project hierarchy. The project includes
local symbols/footprints. The root preview is `exports/power-distro.svg`; open the child sheet for clamp details.
`bom.csv` includes both assembly and offboard parts; `system-bom.csv` lists the
upstream supply and thermal/wiring items separately. Parts with specification-only
entries require selection to that specification; this is not a procurement-locked BOM.

## Circuit and wiring

```text
4S pack OR 12V bench source (never paralleled)
  + -- main fuse -- master switch --+-- monitor J1 (raw battery)
                                   +-- separate 5V buck -- Zybo J17, JP6 WALL
                                   +-- motor converter/input fuse -- J1.1 VIN12
  - --------------------------------------------------------------- J1.2 GND

J1.1 -- D1 (reverse-current blocking) -- BLOCKED12 --+-- SW1 RUN --+-- MOTOR_BUS
                                                  |            |
                                                  +--SW2--R8---+
                                                     PRE 10ohm

MOTOR_BUS -- F1 -- J3.1 -> motor board 0 J1 +12V
          -- F2 -- J4.1 -> motor board 1 J1 +12V
          -- F3 -- J5.1 -> motor board 2 J1 +12V
          -- F4 -- J6.1 -> motor board 3 J1 +12V
J3..J6 pin 2 -> respective motor board J1 GND

J7.1 MOTOR_BUS -- C8 || C9 || C10 -- J7.2 GND
                 three 4700uF/35V capacitors (14,100uF total)
MOTOR_BUS ----- R11 1kohm/1W ------ GND

J8.1 MOTOR_BUS --+-- R9  3ohm/100W --+-- J8.2 DUMP_DRAIN -- Q1 -- GND
                +-- R10 3ohm/100W --+
D2: anodes 1+3 at DUMP_DRAIN; cathode/tab 2 at MOTOR_BUS
```

J2 is the physical two-wire connection for the SW1/SW2/R8 harness:
**J2.1 = BLOCKED12; J2.2 = MOTOR_BUS. Neither pin is ground.**
SW1 is a maintained DC-rated RUN switch. SW2 is a >=2A DC-rated momentary normally-open
precharge pushbutton, in series with R8, parallel to SW1. Both open disconnect the
motor bus from the source. SW2 must be released after SW1 closes.
F1–F4 are external inline fuses upstream of the output terminals, near the bus
split. No separately switched motor branches: staged startup uses drive commands.
A blown branch fuse still isolates that board from the shared clamp; existing local
board capacitors/TVS provision remain important. Never pull a fuse on a moving motor.

The externally mounted parts use native KiCad switch, fuse, resistor and capacitor
symbols. They are marked off-board and have no PCB footprints; use their values
and numbered terminals for harness construction. C8/C9/C10 pin 1 is **positive**. R9/R10 and R11 are
wired externally at the indicated terminals. Fuses/switches/resistors are not
jumper replacements. J8 pin 2 is the MOSFET drain, **not ground**.

The raw-battery splitter/master switch is drawn on the root system sheet. Monitor battery-sense connectors stay wired per the monitor
board design, independently of the regulated motor bus. Do not tie the Zybo or
monitor 5V rails to +5V_CLAMP. Power returns go separately to the common power
return; do not route motor current through signal harnesses.

## Clamp operation

U1 L7805CV produces a local 5V control supply from MOTOR_BUS, so regenerated
energy powers the clamp even with SW1 open. U3 TL431BCLP uses REF tied to cathode
for a nominal 2.495V reference; R5 supplies approximately 2.5mA. No reference
bypass capacitor is fitted (avoid an unanalysed TL431 capacitive stability region).
U2A LM393 compares the positive-feedback sense node to VREF. R1=43.2k, R2=10k,
R3=432k and R4=4.7k give nominal **13.503V ON / 13.026V OFF**. U2B inputs are
terminated and its unused output is explicitly NC. U4 TC4420 drives Q1 through
10ohm; R7 holds the gate low when undriven. D2 recirculates energy from resistor
and cable inductance at Q1 turn-off. Keep this loop short, with D2 close to Q1/J8.

At 13.5V, R9||R10 = 1.5ohm draws approximately **9A / 121.5W** (before MOSFET
losses). This is about 60.8W per resistor, not an unlimited surge rating. The
20A source target does not imply a 20A regenerative sink. Sustained downhill
regeneration or a failed-high converter can exceed the sink's capacity.

A conservative tolerance calculation using 1% resistors, reference initial/drift
allowance, comparator offset/bias and 4.75–5.25V supply gives ON 13.086–13.931V,
OFF 12.608–13.453V. These are calculated corners, not measured acceptance results.
Require converter output/no-load overshoot to remain below the measured OFF
threshold with margin. Start at **12.0V at J1**, accepting D1's drop; do not turn
up an adjustable converter simply to compensate that drop without rechecking the
no-load threshold. Staged startup permits this modest loss of motor-bus voltage.

## Startup and shutdown

1. Start with SW1 open, SW2 released, STOP asserted, drive inhibited and wheels
   lifted. Keep existing hardware ITRIP calibration requirements. All four power
   branches may remain connected. Power monitor and Zybo first; inspect status.
2. Enable the regulated motor source at 12.0V. Hold SW2 for at least **two seconds**.
   R8 limits initial capacitor charging current to approximately 1.2A (less D1
   drop). With 14,100uF plus four 220uF local capacitors, ideal five-time-constant
   charging is 0.749s; two seconds allow control-supply startup and loading.
3. Measure BLOCKED12 and MOTOR_BUS: close SW1 only once their difference is
   **below 1V** and the clamp's 5V rail is stable. If it does not settle, stop and
   investigate; do not bypass a short or heavy load by closing SW1. Release SW2.
4. Clear inhibition only through the existing commissioning procedure. Start one
   motor at low duty, wait for its current to settle, then add the next motor.
   Do not command simultaneous zero-to-full steps or immediate full reversal.
   No automatic startup sequencer or firmware modification is included here.
5. To stop normally, command zero/coast or use the existing STOP mechanism. Open
   SW1 after wheels stop. For urgent power removal, opening SW1 leaves the clamp
   connected to all unblown motor branches. Do not disconnect J7/J8 or their GND.
6. Discharge via R11. At 14,100uF + four 220uF, ideal 12V-to-1V bleed time is about
   38s; allow **60s and measure** before handling. The bus may be re-energized by
   turning the wheels. USB can independently keep logic alive.

## Thermal and construction requirements

- R9/R10: Vishay RH1003R000FJ01, two 3ohm/100W/1% chassis resistors. Their wattage
  requires the manufacturer's heatsink conditions, not free-air mounting.
  Use thermal compound, a metal mounting plate/heatsink and guarded hot surfaces.
  Initial scope is intermittent supervised stops, not continuous downhill duty.
- D1 STPS30100ST: anodes 1 and 3 connected together; cathode/tab 2 at BLOCKED12.
  Its documented loss expression is about **11.9W at 20A**. Provide a heatsink
  around <=3 C/W sink-to-ambient for a 40C ambient prototype target, including
  junction/interface temperature checks. Its tab is live; isolate it electrically
  if sharing metal with Q1. D2 uses the same part as a flyback diode.
- Q1 IRLZ44NPBF: logic-level 55V MOSFET with specified resistance at low gate
  voltage. Use a heatsink; allow roughly 4W conduction loss at 9A with a hot
  resistance allowance of 50mohm, plus switching loss. Verify junction estimates
  and switching waveforms. Do not substitute a non-logic-level IRFZ44N.
- C8/C9/C10: three matched Panasonic EEUHD1V472 capacitors in parallel,
  each 4700uF/35V and 1.91Arms at 120Hz per manufacturer. Total 14,100uF,
  nominal combined rating 5.73Arms with balanced current sharing. At 50% duty
  and 9A dump current, ideal clamp ripple can approach 4.5Arms. This leaves
  margin for clamp ripple alone, but motor PWM ripple, frequency multipliers,
  temperature and unequal sharing still require measurement. Use equal short
  leads and keep the bank close to Q1/distribution. Recalculate precharge if
  changing the bank. This increases the earlier proposed 4700uF deliberately.
- Use a heavy-wire/star or busbar construction for high current; no solderless
  breadboard and no assumption that unrouted PCB footprints carry 20A. Suggested
  short trunk: 12AWG copper; branches: 16AWG, subject to installation/temperature
  and fuse coordination. Small comparator ground returns separately to Q1 source /
  C8 negative, not along the high-current drain/resistor path.
- F1–F4 provisional 5A automotive DC fuses protect branch wiring. Confirm clearing
  curves and startup compatibility. They do not establish semiconductor protection.
  Source fuse (target <=20A motor branch) and main battery fuse must be coordinated
  with actual wiring, converter input draw and fault current before battery use.
- Existing motor-board schematic C1 is 220uF/25V (README's old 100uF line is stale).
  Existing D1 TVS provision may be DNP in the assembly. This clamp adds no claim
  that a TVS was fitted or that it can absorb repeated braking energy.

## Validation and remaining work

Run from this directory:

```sh
python3 tools/system.py
python3 tools/validate.py
kicad-cli sch export svg -o exports power-distro.kicad_sch
```

KiCad 10.0.8 ERC: zero violations. The independent exported-netlist checker covers
comparator polarity, reference, gate drive, reverse diode, precharge, external
resistors, fuse branches and supply shorts. The simple RC model handles nominal
1/5/8A, 100ms regenerative pulses below 13.53V and deliberately shows a 12A pulse
rising to approximately 18V. It assumes 10us switching latency and excludes cable
inductance, capacitor ESR, comparator/driver startup and thermal dynamics. It is
not a SPICE device model or hardware qualification.

Before motor tests: use a current-limited source, sweep bus voltage with SW1 open
and confirm thresholds with the actual resistor bank installed; scope gate/drain
and clamp cycling. Verify behavior on a slow voltage ramp and rapid bus step,
including cold power-up from a spinning motor. Then test short injected pulses
starting below 1A and progressively increasing, measuring voltage and temperature.
Do not use a voltage-source sweep that simply fights the clamp at full current.
Proceed to one motor, then staged four-motor acceleration/coast/reversal tests.
Record peak bus voltage, dump current/energy, capacitor ripple and component
case temperatures. Converter model/thermal capability, mechanical heatsinking,
PCB routing, physical tests and fabrication approval remain outstanding.

## Primary references

- [Microchip TC4420/4429](https://ww1.microchip.com/downloads/en/DeviceDoc/21419D.pdf)
- [TI TL431](https://www.ti.com/lit/ds/symlink/tl431.pdf)
- [TI LM393](https://www.ti.com/lit/ds/symlink/lm393.pdf)
- [ST STPS30100ST](https://www.st.com/resource/en/datasheet/stps30100st.pdf)
- [ST L78](https://www.st.com/resource/en/datasheet/l78.pdf)
- [Infineon IRLZ44N](https://www.infineon.com/assets/row/public/documents/24/49/infineon-irlz44n-datasheet-en.pdf)
- [Vishay RH/NH resistors and heatsink requirements](https://www.vishay.com/docs/30201/rhnh.pdf)
- [Panasonic C8](https://industrial.panasonic.com/ww/products/pt/aluminum-cap-lead/models/EEUHD1V472)
- [Phoenix 1714971](https://www.phoenixcontact.com/en-us/products/printed-circuit-board-terminal-mkds-5-2-95-1714971)

Copilot import provenance is retained in `tools/imported-layout.kicad_sch`.
`tools/finalize.py` uses the repository's native generation approach to add the
unsupported offboard harness parts and fix imported library metadata: L7805 OUT
is power_out, LM393 outputs are open collector, tied TC4420 pin 6 is passive
(pin 7 output), and C5 pin directions are corrected without changing its polarity.
It also adds explicit unused-pin NC marks and genuine external-supply power flags;
ERC checks are not suppressed. The imported LM4040 search result had inconsistent
pin information and was not used; the selected reference is TL431BCLP.

## Breadboard prototype layout

See [breadboard/BUILD.md](breadboard/BUILD.md) for the hole-addressed comparator
layout, wired power-assembly drawing, through-hole parts and checked CSV
connections. The gate driver and motor-current paths remain soldered/offboard.
