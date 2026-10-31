# Issue register — DMOTOR control boards (2026-10-30 review)

Status of each issue: **OPEN** (needs a decision or hardware change),
**GATED** (verify at bring-up/receiving, no change yet), **FIRMWARE**
(resolved in monitor firmware, no hardware change), **CLOSED**.

## I1 — nFAULT idles at 5 V into a non-5V-tolerant ESP32 input — CLOSED (fixed 2026-10-30)

The Pololu #5238 carrier has an **onboard 10 kΩ pull-up from nFAULT to its
VDD pin** (Pololu product page). The motor board wires carrier **VDD and
SLEEP to +5 V**, so nFAULT idles near 5 V; with the board's R9 10 kΩ to +3V3
the divider still sits ≈4.2 V. The line routes via J4.6 to an ESP32-S3 GPIO,
whose absolute maximum is ≈3.6 V — **out of spec whenever no fault is
latched.**

**Proposed resolution: move carrier VDD and SLEEP from +5 V to +3V3** (one
net change on the motor board). The carrier logic range is 3–5.5 V, the
DRV8263 logic inputs (EN/PH/DRVOFF, driven at 5 V pull-up/3.3 V logic) are
rated independently of VDD, and the change adds a fail-safe: with the MON
harness unplugged, +3V3 disappears, SLEEP falls, and the driver sleeps
(coast). R9 then simply parallels the carrier pull-up at 3.3 V.
**Implemented 2026-10-30 (user approved overwriting hand edits):** carrier
VDD and SLEEP moved to +3V3 (C3 bypass follows); motor board regenerated,
rerouted, silkscreened (ERC 0, parity OK, DRC 0/0) and the panel, gerbers
and BOM rebuilt (panel DRC 0/0).

## I2 — INA226 addressing — CLOSED (superseded by dual-bus change)

The battery module now lives on its own local I2C bus (see I3), so A0 straps
alone suffice. Assignment:

| Device | Bus | A1 | A0 | Address |
|---|---|---|---|---|
| Motor 0 | I2C0 (harness) | GND | GND | 0x40 |
| Motor 1 | I2C0 (harness) | GND | VS | 0x41 |
| Motor 2 | I2C0 (harness) | GND | SDA | 0x42 |
| Motor 3 | I2C0 (harness) | GND | SCL | 0x43 |
| Battery (monitor) | I2C1 (local) | GND | GND | 0x40 (default, no straps) |

## I3 — I2C bus across four 0.5 m harnesses — MITIGATED, still GATED (low)

**2026-10-30: the monitor now uses both ESP32-S3 I2C controllers.** The
harness bus (I2C0, GPIO15/16, R7/R8) carries only the four motor-board
modules; the battery module moved to a local bus (I2C1, GPIO21/48, R16/R17).
The harness star remains four runs (~200–400 pF total); at bring-up measure
rise time with all boards connected; if marginal, fit 2.2 kΩ at R7/R8 and
stay at ≤100 kHz. Keep SDA/SCL twisted with GND, away from motor leads. The
local bus is short and uncritical.

## I4 — STOP chain semantics and transient margin — FIRMWARE (corrected 2026-10-31)

The STOP chain is one series conductor: monitor GND → NC switch → MON0 →
board 0 (J4.9/J4.10 bridged at Q1's emitter) → MON1 → … → MON3 → STOP_SENSE
(10 kΩ pull-up, GPIO40). Ground enters at the **switch end**, so the passive
behavior is position-dependent:

- **Opening the STOP switch** removes the ground return for the entire
  chain: every Q1 loses its emitter path → **all four boards coast
  passively.** This is the guaranteed last-resort stop.
- **A mid-chain break** (cut harness, unplugged MON connector) passively
  coasts only the boards **beyond the break** (toward STOP_SENSE). Boards
  between the switch and the break keep their ground return and remain
  enable-capable; they are stopped by **firmware**, which sees STOP_SENSE
  float high and drops all permits (ms-scale). An earlier claim here that
  any harness break passively stops all motors was too strong — stopping
  the grounded-side boards depends on the monitor firmware (and, one level
  up, HB loss stopping FPGA drive).

Transient margin: during switch bounce with permits still driven, conducting
B–E junctions can hold the node near PERMIT−V_BE ≈ 2.6 V, only ~0.13 V above
the S3's V_IH (≈2.47 V). Firmware rule: treat any STOP_SENSE sample that is
not solid-low as STOP — drop all permits immediately (cutting the
transistors off snaps the node to 3.3 V), then require qualified release
plus a deliberate ARM cycle. The monitor cannot distinguish STOP from a
broken chain; both are treated as STOP.

## I5 — MON harness unplug leaves monitor inputs floating — FIRMWARE (low)

An unplugged motor board takes its +3V3, NFAULTn pull-up and INA226 with it;
the monitor's NFAULTn and IPROPIn inputs float while PERMITn goes nowhere
(board coasts via DRVOFF pull-up — safe). Firmware must treat loss of the
board's INA226 (I2C timeout) as a fault for that channel and ignore floating
NFAULT/IPROPI readings rather than interpreting them.

## I6 — Fabrication gates — GATED

- ESP32-S3-DevKitC-1 socket-row spacing (22.86 mm assumed) and USB-end
  overhang against the physical module.
- HiLetgo INA226 header pin order against the received batch; remove onboard
  shunts and I2C pull-ups on all five modules.
- Fab V-cut copper setback: boards use 0.5 mm copper-to-edge; confirm it
  meets the fab's V-cut requirement (commonly 0.4–0.5 mm; more for 2 oz).
- **Copper weight: order the panel with 2 oz outer copper** for the motor
  boards' 2 mm current paths. The board files still carry KiCad's nominal
  1 oz stackup — copper weight is an ordering parameter, not encoded in the
  gerbers; record it on the fab order.
- **D03b (dmotor) is a release gate:** the carrier's ITRIP pin is
  unconnected on the motor board and the carrier's default current limit is
  ≈10 A versus the documented 2.3–2.6 A motor stall figures. The carrier's
  current-limit components must be selected/qualified (and the coast truth
  table measured) before powered motor use — this remains the primary fast
  current protection in the architecture.
- **Panel/boards exceed common 100 × 100 mm promotional pricing:** each
  board is now 101.6 × 76.2 mm and the panel 213.3 × 238.7 mm. If promo
  pricing matters, the boards would need to shrink below 100 mm; current
  sizing favors the uniform V-cut panel instead.

## I7 — Companion work not in this repo — OPEN (dmotor side)

- PL heartbeat-qualifier RTL (latches the external fault when HB edges stop)
  and the HALT_OUT wiring to the monitor are not yet implemented in dmotor.
  Concretely: the current deployment's `halt_async` comes from AXI GPIO
  only, and `platforms/arty-z7-20/constraints/arty-z7-20.xdc` explicitly
  routes no external HALT input. Required: allocate PL pins (HB in,
  HALT_OUT out, UART RX/TX) on a Pmod, add the bounded-latency HB qualifier
  RTL, and extend the constraints.
- Monitor ESP32-S3 firmware (arm/fault/HB state machine per
  DMOTOR_CONTROL.md §6, I2C scan/calibration, telemetry protocol) is not yet
  written.

## I8 — Pin the exact ESP32-S3-DevKitC-1 revision — GATED (low)

The DevKitC-1's addressable RGB LED data input shares **GPIO48 on the
original revision** and **GPIO38 on v1.1**. This design uses GPIO48 = SCL2
(local I2C) and GPIO38 = HB — so on either revision one signal also drives
the LED's DIN. Electrically this is a benign high-impedance load (the LED
may flicker meaninglessly), but it must be treated as a validated shared
function, not ignored: **specify the exact module and board revision in the
order** (prefer v1.1: HB's 100 Hz square wave on the LED input is harmless
and even a liveness indicator), confirm the revision on receipt, and
optionally remove the LED. Do not treat DevKitC variants as interchangeable;
also confirm the module's PSRAM variant leaves GPIO35–37 unused as assumed.

## Non-issues reviewed and closed

- **CD4050 inputs with FPGA unpowered:** CD4050B inputs tolerate voltages
  above VDD by design; 5 V encoder signals with VDD absent are safe.
- **STOP chain current path:** Q1 emitter currents (~0.5 mA/board) through
  the chain and switch are negligible; sense levels unaffected when closed.
- **IPROPI_F levels:** divided by 2, ≤≈2.5 V at the ESP32 ADC — in range.
- **Monitor ADC clamps back-feeding +3V3:** microamp-scale through the
  1N4148s with the ESP unpowered — harmless.
- **PERMIT at boot:** S3 GPIOs are high-impedance at reset; the motor
  boards' 100 kΩ base pull-downs hold Q1 off → coast.
