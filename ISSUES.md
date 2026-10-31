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

## I4 — STOP_SENSE transient logic margin — FIRMWARE (low)

The STOP chain is one node: switch-to-GND at the monitor, through all four
boards (J4.9/J4.10 bridged on-board at Q1's emitter), returning to
STOP_SENSE (10 kΩ pull-up, GPIO40). Closed: 0 V (clearly low). Open: all Q1s
cut off and the node settles at 3.3 V (clearly high) — **the passive coast
guarantee is unaffected.** During the opening transient with permits still
driven, conducting B–E junctions can hold the node near PERMIT−V_BE ≈ 2.6 V,
only ~0.13 V above the S3's V_IH (≈2.47 V). Firmware rule: treat any
STOP_SENSE sample ≠ solid low as STOP — drop all permits immediately (which
cuts the transistors off and snaps the node to 3.3 V), then require the
qualified-released state plus a deliberate ARM cycle. Note the monitor
cannot distinguish STOP from a broken chain/unplugged harness; both are
treated as STOP.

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
- Copper weight decision for the motor boards' 2 mm current paths
  (2 oz recommended) — affects the whole panel.
- D03b (dmotor): carrier ITRIP configuration and coast truth table remain
  the primary fast current protection and are still open.

## I7 — Companion work not in this repo — OPEN (dmotor side)

- PL heartbeat-qualifier RTL (latches the external fault when HB edges stop)
  and the HALT_OUT wiring to the monitor are not yet implemented in dmotor.
- Monitor ESP32-S3 firmware (arm/fault/HB state machine per
  DMOTOR_CONTROL.md §6, I2C scan/calibration, telemetry protocol) is not yet
  written.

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
