# Monitor firmware architecture — ESP32-S3 (PLAN, not yet implemented)

Status: architecture plan agreed 2026-11-01. No code exists yet (ISSUES.md
I7). This document is the contract the implementation must satisfy; the
hardware facts referenced here are from the rev A monitor/motor boards and
dmotor/DMOTOR_CONTROL.md §6.

## Current ownership and design authority — 2026-11-03

**ESP32 firmware will be included in the dmotor repository**, under
`dmotor/software/esp32/`, together with its host-testable core and tests.
See [the firmware plan](../../dmotor/software/esp32/README.md) and
[the current recovery contract](../../dmotor/docs/recovery_transition_contract.md).
From this file's location, those workspace-relative links resolve via the
sibling checkout only when the repositories share the documented workspace.

The sections below retain the original architecture plan as historical input.
Their recovery, HB-in-FAULT, task timing and ownership statements are superseded
where they conflict with the current dmotor proposal. They do not establish
implemented firmware or a second current recovery contract. PCB/assembly sources
remain here; firmware source, shared UART schema and tests belong in dmotor.

## 1. Platform and ground rules

- **ESP-IDF (FreeRTOS), ESP32-S3-DevKitC-1, both radios permanently
  disabled** (no WiFi/BT tasks, no RF calibration — reduces current, jitter
  and attack surface).
- Language: C (IDF component layout). No dynamic allocation after init.
- **Fail-safe invariant: every abnormal path must end in "all permits
  low".** The hardware backstop (MAX706R + 74HC08 gate, ISSUES.md I10)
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
| HB | 21 | **GPIO out, software toggled only** | feeds MAX706R WDI + Zynq (moved from GPIO38 2026-11-02: revision-agnostic vs the DevKit RGB LED) |
| SDA/SCL | 15/16 | I2C0 master 100 kHz | 4× INA226 @ 0x40–0x43 |
| TXD/RXD | 17/18 | UART1 | telemetry to Zynq PL, advisory only |
| IPROPI0–3 | 4/5/6/7 | ADC1 ch3–6 | 0–2.5 V, 300 mV/A ÷ 2 |
| ADC_FULL / ADC_MID | 1/2 | ADC1 ch0/1 | battery dividers, clamped |

## 3. Task set (FreeRTOS)

| Task | Prio | Period | Duty |
|---|---|---|---|
| `safety_cycle` | highest app | **10 ms** | the ONLY place that reads sensors, runs the state machine, writes permits, and toggles HB |
| `fault_isr` → latch+queue | ISR | event | NFAULTn / ALERT / STOP / HALT edges: **set the sticky inhibit latch AND drop all permits in the ISR itself** (direct register writes), then post a diagnostic event. The queue carries diagnostics only — overflow can never lose the inhibit, because the latch is the fault memory |
| `telemetry` | low | 50–100 ms | UART frames; never blocks `safety_cycle` |
| `console` | lowest | — | debug CLI on the DevKit USB port; fault injection only in debug builds |

One-core pinning: all safety work on core 0; telemetry/console on core 1.
IDF task WDT subscribes `safety_cycle`; interrupt WDT and brownout detector
enabled. Brownout/reset ⇒ GPIOs revert to hi-Z ⇒ coast (hardware).

## 4. HB / watchdog gating (the central rule)

HB is toggled at the END of a `safety_cycle` iteration **only if all of
the following held in this cycle**:

1. all 6 ADC channels read and plausible (clamps/range checks),
2. every expected INA226 has data **no older than 25 ms** (freshness by
   conversion-ready flag/sequence counter — see below),
3. the state machine executed and permit outputs were written,
4. no watchdog-relevant error was raised.

**INA226 timing (corrected 2026-11-01):** a 16-average/1.1 ms configuration
updates only every ~35 ms and can never be "fresh each 10 ms cycle".
Instead the INA226s run **continuous mode, 588 µs conversion × 4 averages
(shunt+bus ≈ 4.7 ms refresh)**; `safety_cycle` reads the latest result
asynchronously and enforces the 25 ms age limit. Every I2C transaction has
a **2 ms timeout**; a NACK/timeout or an age-limit miss on the same sensor
for **3 consecutive cycles** is a latched fault. HB therefore gates on
*bounded staleness*, not an impossible per-cycle conversion. Watchdog
hardware is a MAX706R (reset threshold 2.63 V for the 3.3 V rail; timeout
1.6 s typical, **2.25 s worst case** — the guaranteed shutdown bound);
verify WDI V_IH against the ESP32 output on part receipt (ISSUES I10).

10 ms cycle ⇒ 50 Hz HB square wave when healthy. A hung/looping/starved
application stops HB ⇒ the MAX706R drops the hardware permit gate within
**2.25 s worst case** and the Zynq qualifier (dmotor side, I7) stops PWM
independently. HB must NEVER be produced by LEDC/MCPWM/RMT or a timer
callback.

**Watchdog recovery is NOT latched (identified in review):** the MAX706R
releases ~WDO as soon as WDI transitions resume, so a firmware recovery
with stale-high PERMIT registers could theoretically re-enable the gate
without a deliberate re-arm. Layered mitigation, all mandatory:

1. **IDF task WDT at 500 ms (panic → chip reset)** — below the MAX706R's
   1.0 s minimum window, so a starved `safety_cycle` resets the chip
   (GPIOs hi-Z, RN1 pulls the gate inputs low) *before* the external
   watchdog ever trips; the external part only matters when the chip is
   wedged beyond the task WDT.
2. Boot sequence writes permits LOW and enters `SAFE` before the first HB
   toggle — any reset path is safe.
3. The **Zynq PL qualifier latches HB loss until an explicit handshake**
   (dmotor requirement, I7): even a theoretical gate re-open cannot
   restart motion because PWM stays inhibited.
4. **P1 bench test must include the recover-without-reset scenario**
   end-to-end (suspend `safety_cycle`, resume it, verify no motion without
   a deliberate ARM and Zynq handshake).

## 5. State machine (per DMOTOR_CONTROL §6)

States: `BOOT → SAFE → ARM_PENDING → ARMED → FAULT(latched)`

- `BOOT`: configure pins (permits low first), I2C scan vs. expected mask,
  load NVS calibration, self-test (divider plausibility at rest).
- **ADC plausibility windows:** each battery channel has a plausible range
  (mid ≈ 0.9–1.7 V, full ≈ 1.3–2.5 V at the pins). Readings above the
  window — e.g. the ≈3.0 V produced by a miswired balance plug, which is
  beyond the S3's ~2.9 V effective measurement range — are treated as an
  **over-range fault code** (latched, blocks arming), never as a voltage
  measurement.
- `SAFE`: permits low, telemetry running. Entry state after any stop.
- `ARM_PENDING → ARMED`: ARM button edge accepted only if STOP_SENSE solid
  low for N=10 consecutive cycles, no faults, packs in range, imbalance
  < 0.3 V. Permits raised per-channel (population mask).
- `FAULT`: permits low, **first cause latched** with timestamp + snapshot
  (ring buffer; NVS persistence is **deferred to the telemetry task**, never
  in the safety path). Exit only by STOP-cycle + fresh ARM.
- **Atomicity rule (2026-11-01):** the sticky inhibit latch set by ISRs is
  checked **atomically inside the final permit-write critical section** —
  a `safety_cycle` iteration that computed an enable mask before an ISR
  fired can never re-assert permits afterwards.
- **Level checks, not edges:** arming re-reads all fault inputs as levels
  (catches faults already active at boot); a disappearing hardware inhibit
  (watchdog recovery, HALT release) never auto-restarts motion — always
  back through `SAFE` + deliberate ARM.
- **FPGA handshake:** HALT assertion is acknowledged over UART (state +
  first cause); rearm after HALT requires HALT released, Zynq ack, and a
  fresh ARM press. **Superseded on adoption by the joint transition
  contract** (dmotor docs/recovery_transition_contract.md, PROPOSED
  2026-11-03): HB becomes liveness-only (keeps toggling in FAULT with
  permits low), which removes the review-R3 circular wait, and UART is
  authoritative only inside the explicit recovery exchange defined there.
- STOP rule: any STOP_SENSE sample ≠ solid low ⇒ immediate `SAFE`/`FAULT`
  (cannot distinguish switch from broken chain — both treated as STOP,
  ISSUES.md I4). Release requires N consecutive solid-low cycles + ARM.

Event sources and reactions (ms-scale; µs-scale protection is the carrier
ITRIP, not firmware): NFAULTn ↓, ALERT ↓ (INA226 limit regs pre-armed),
HALT_IN ↑, STOP_SENSE ↑, battery LVC per pack, imbalance, IPROPI threshold,
I2C timeout/NACK, ADC implausibility, UART loss (advisory log only).

## 6. Telemetry roles (DMOTOR_CONTROL §4 note)

- INA226 = **supply-side** power/energy/trends only (never winding-current
  proof); the operating configuration is the §4 continuous 588 µs × 4-avg
  profile — document the resulting ALERT latency alongside it.
- IPROPI ADC = driver current telemetry (sampled every cycle, median-of-3).
- Battery current estimate = power conversion through the regulator
  (I_batt ≈ 12 V·ΣI_feed/(V_batt·η) + others) — coulomb count is an
  estimate; protection rests on per-pack voltage thresholds.
- Stall policy (contradiction resolved 2026-11-01): **primary stall
  detection is local** — IPROPI/INA thresholds persisting over a time
  window. Encoder data arriving over UART only *enriches* the policy
  (earlier detection); its absence degrades detection latency but never
  disables protection, keeping UART genuinely advisory.

## 7. Configuration and calibration (NVS)

- Channel population mask (1–4 motors; unused MON headers shunted, I4).
- One-point divider calibration (at rest), INA226 cal registers, thresholds
  (LVC, imbalance, current limits), HB expectations.
- Calibration mode entered only from `SAFE` via console/UART command.

## 8. Implementation phases (each gated by a bench test)

- **P0 bring-up:** pin map, I2C scan, ADC calibration readout, UART echo.
  Gate: all 4 INA226s enumerate; divider readings match DMM.
- **P1 safety core:** state machine, permits, HB gating, watchdogs.
  Gate: kill `safety_cycle` on purpose → verify the task WDT's 500 ms
  timeout and measure the additional latency until reset forces permits
  low. Verify the total shutdown time from the last successful watchdog
  service is below the MAX706R's 1.00 s minimum timeout, accounting for
  the timing of the last HB edge. With the task WDT disabled for the test,
  verify the MAX706R drops permits within 2.25 s of the last HB edge.
  Include the recover-without-reset scenario (§4) and STOP bounce test
  per I4.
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
