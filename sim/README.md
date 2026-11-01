# Circuit simulation decks (ngspice)

Headless ngspice decks for the design questions that can be answered by
simulation, each mapped to an issue-register gate. Run all:
`./run_sims.sh` (needs ngspice; validated with ngspice-45).

What is deliberately NOT here: ITRIP/DIAG level-band behavior (internal
comparators of a gated datasheet — bench-only, see ISSUES I6), whole-board
simulation (module-level black boxes), and the DRV8263 power stage (use
TI's PSpice/TINA models if that becomes necessary).

## stop_chain.cir — ISSUES I4

STOP chain with all four motor boards' Q1 driven (worst case: permits high)
and the NC switch opening with contact bounce. **Result: the chain node
crosses the ESP32-S3 V_IH (2.475 V) within ~1 µs of contact opening and
settles at the full 3.3 V pull-up level** — the 2.6 V (PERMIT−V_BE) floor
from the I4 analysis is only a microsecond-scale charging transient, not a
sustained level, because the open chain has no DC sink: the B-E junctions
*charge* the node and then cut off. Bounce re-closures pull it back low;
firmware latches the first non-low sample (FIRMWARE.md §5). I4's margin
concern is therefore weaker than documented — detection is robust.

## i2c_rise.cir — ISSUES I3

Open-drain release with 4.7 k pull-ups vs harness capacitance:

| C_bus | t_rise (30–70 %) | vs 1000 ns standard-mode limit |
|---|---|---|
| 100 pF | 398 ns | OK |
| 200 pF | 796 ns | OK |
| 400 pF | 1593 ns | **violates** |
| 600 pF | 2389 ns | **violates** |
| 400 pF @ 2.2 k | 746 ns | OK (the documented mitigation works) |

So the bring-up rise-time measurement decides: ≲250 pF total keeps R7/R8 =
4.7 k; more capacitance means fitting 2.2 k (verified margin at 400 pF).

## adc_frontend.cir — divider/clamp verification (monitor)

Midpoint channel (750 k/300 k, 10 k series, 100 n, 1N4148 clamp): settles
to 2.4005 V (+0.02 % vs ideal 2.400 V), 0.1 % settling in **147 ms**
(τ ≈ 22 ms — a deliberate ~7 Hz filter; battery-rate sampling unaffected),
ESP32 S/H droop unmeasurable (10 pF vs 100 n), and a 14 V overvoltage
fault clamps the pin at **3.60 V with 1.8 µA** into the rail — at the S3's
VDD+0.3 absolute-max boundary with harmless current, confirming the
"non-issue" entry.

## bus12_transient.cir — ISSUES I6 (bulk/TVS/regen gate)

Non-sinking 12 V regulator (series diode), 2 µH harness, C1 + ceramics +
P6KE16A TVS; braking returns a net 3 A for 20 ms. **Result: the TVS clamps
the bus at 17.9 V (safe vs the 65 V carrier) but absorbs ~1.05 J — about
2× a P6KE16A's single-pulse rating — and bulk capacitance barely helps
(220 µF → 1.049 J, 470 µF → 1.022 J).** This quantifies the review
warning: the TVS is only adequate for short spikes; sustained regen needs
the vehicle regulator to sink current, a brake/dump resistor, or
firmware-bounded braking. Measure the real regen profile at bring-up
before sizing the clamp.
