# Monitor firmware architecture — ESP32-S3 (PLAN, not yet implemented)

Status: architecture plan agreed 2026-11-01. No code exists yet (ISSUES.md
I7). This document is the contract the implementation must satisfy; the
hardware facts referenced here are from the rev A monitor/motor boards and
dmotor/DMOTOR_CONTROL.md §6.

## 1. Platform and ground rules

- **ESP-IDF (FreeRTOS), ESP32-S3-DevKitC-1, both radios permanently
  disabled** (no WiFi/BT tasks, no RF calibration — reduces current, jitter
  and attack surface).
- Language: C (IDF component layout). No dynamic allocation after init.
- **Fail-safe invariant: every abnormal path must end in "all permits
  low".** The hardware backstop (MAX705 + 74HC08 gate, ISSUES.md I10)
  guarantees this even if firmware wedges — firmware must never defeat it
  (no HB from timers/PWM peripherals; see §4).
- Boot invariant: S3 GPIOs are high-impedance at reset and the motor
  boards' 100 k base pull-downs hold coast. Firmware must configure PERMIT
  pins LOW *before* switching them to outputs, and only ever raise them
  from the ARMED state.

## 2. Pin/peripheral contract (from the schematic)

| Signal | GPIO | Peripheral | Notes |
|---|---|---|---|
| PERMIT0–3_CPU | 8/9/10/11 | GPIO out | gated by U5 before the harness |
| NFAULT0–3 | 12/13/14/42 | GPIO in + ISR | pulled up 3V3 on motor boards |
| ALERT | 47 | GPIO in + ISR | wire-OR of INA226 ALE, 10 k pull-up |
| ARM | 41 | GPIO in | NO button to GND, 10 k pull-up, debounce 20 ms |
| STOP_SENSE | 40 | GPIO in (+ISR) | **any non-solid-low sample = STOP** |
| HALT_IN | 39 | GPIO in + ISR | FPGA request (also hardwired into U5) |
| HB | 38 | **GPIO out, software toggled only** | feeds MAX705 WDI + Zynq |
| SDA/SCL | 15/16 | I2C0 master 100 kHz | 4× INA226 @ 0x40–0x43 |
| TXD/RXD | 17/18 | UART1 | telemetry to Zynq PL, advisory only |
| IPROPI0–3 | 4/5/6/7 | ADC1 ch3–6 | 0–2.5 V, 300 mV/A ÷ 2 |
| ADC_FULL / ADC_MID | 1/2 | ADC1 ch0/1 | battery dividers, clamped |

## 3. Task set (FreeRTOS)

| Task | Prio | Period | Duty |
|---|---|---|---|
| `safety_cycle` | highest app | **10 ms** | the ONLY place that reads sensors, runs the state machine, writes permits, and toggles HB |
| `fault_isr` → queue | ISR | event | NFAULTn / ALERT / STOP / HALT edges: **drop all permits in the ISR itself** (direct GPIO register write), then post the event; `safety_cycle` confirms and latches first cause |
| `telemetry` | low | 50–100 ms | UART frames; never blocks `safety_cycle` |
| `console` | lowest | — | debug CLI on the DevKit USB port; fault injection only in debug builds |

One-core pinning: all safety work on core 0; telemetry/console on core 1.
IDF task WDT subscribes `safety_cycle`; interrupt WDT and brownout detector
enabled. Brownout/reset ⇒ GPIOs revert to hi-Z ⇒ coast (hardware).

## 4. HB / watchdog gating (the central rule)

HB is toggled at the END of a `safety_cycle` iteration **only if all of
the following completed in this cycle**:

1. all 6 ADC channels read and plausible (clamps/range checks),
2. all expected INA226s answered (bus mask, §7) with fresh conversions,
3. the state machine executed and permit outputs were written,
4. no watchdog-relevant error was raised.

10 ms cycle ⇒ 50 Hz HB square wave when healthy. A hung/looping/starved
application stops HB ⇒ MAX705 drops the hardware permit gate in ≤1.6 s and
the Zynq qualifier (dmotor side, I7) stops PWM independently. HB must NEVER
be produced by LEDC/MCPWM/RMT or a timer callback.

## 5. State machine (per DMOTOR_CONTROL §6)

States: `BOOT → SAFE → ARM_PENDING → ARMED → FAULT(latched)`

- `BOOT`: configure pins (permits low first), I2C scan vs. expected mask,
  load NVS calibration, self-test (divider plausibility at rest).
- `SAFE`: permits low, telemetry running. Entry state after any stop.
- `ARM_PENDING → ARMED`: ARM button edge accepted only if STOP_SENSE solid
  low for N=10 consecutive cycles, no faults, packs in range, imbalance
  < 0.3 V. Permits raised per-channel (population mask).
- `FAULT`: permits low, **first cause latched** with timestamp + snapshot
  (ring buffer, persisted to NVS). Exit only by STOP-cycle + fresh ARM.
- STOP rule: any STOP_SENSE sample ≠ solid low ⇒ immediate `SAFE`/`FAULT`
  (cannot distinguish switch from broken chain — both treated as STOP,
  ISSUES.md I4). Release requires N consecutive solid-low cycles + ARM.

Event sources and reactions (ms-scale; µs-scale protection is the carrier
ITRIP, not firmware): NFAULTn ↓, ALERT ↓ (INA226 limit regs pre-armed),
HALT_IN ↑, STOP_SENSE ↑, battery LVC per pack, imbalance, IPROPI threshold,
I2C timeout/NACK, ADC implausibility, UART loss (advisory log only).

## 6. Telemetry roles (DMOTOR_CONTROL §4 note)

- INA226 = **supply-side** power/energy/trends only (never winding-current
  proof); configure conversion time + averaging explicitly (e.g. 1.1 ms ×
  16 avg) and document the resulting alert latency.
- IPROPI ADC = driver current telemetry (sampled every cycle, median-of-3).
- Battery current estimate = power conversion through the regulator
  (I_batt ≈ 12 V·ΣI_feed/(V_batt·η) + others) — coulomb count is an
  estimate; protection rests on per-pack voltage thresholds.
- Stall policy = encoder feedback (via Zynq UART, advisory) + time/current.

## 7. Configuration and calibration (NVS)

- Channel population mask (1–4 motors; unused MON headers shunted, I4).
- One-point divider calibration (at rest), INA226 cal registers, thresholds
  (LVC, imbalance, current limits), HB expectations.
- Calibration mode entered only from `SAFE` via console/UART command.

## 8. Implementation phases (each gated by a bench test)

- **P0 bring-up:** pin map, I2C scan, ADC calibration readout, UART echo.
  Gate: all 4 INA226s enumerate; divider readings match DMM.
- **P1 safety core:** state machine, permits, HB gating, watchdogs.
  Gate: kill `safety_cycle` on purpose → MAX705 drops permits ≤1.6 s
  (hardware test); STOP bounce test per I4.
- **P2 thresholds + telemetry + calibration + fault log.**
- **P3 dmotor integration:** Zynq HB qualifier RTL (I7), HALT handshake,
  UART protocol (framed, CRC16, 10–20 Hz).
- **P4 qualification:** I3 rise time, I4 transient, D03b support tooling
  (ITRIP calibration helper readouts), fault-injection matrix.

## 9. Simulation / verification aids

See sim notes in the workspace README section (SPICE decks for the STOP
chain, ADC front-end, BUS12 transients and I2C rise time; Wokwi/QEMU for
firmware logic against scripted peripherals). The state machine shall be
written host-compilable (pure C, no IDF types in the core) so it can be
unit-tested off-target.
