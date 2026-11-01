# Circuit simulation decks (ngspice)

Headless ngspice decks for the design questions that can be answered by
simulation, each mapped to an issue-register gate. Run all:
`./run_sims.sh` (wraps `run_sims.py`, which parses the RESULT lines,
asserts acceptance criteria and **exits non-zero on any failure**;
validated with ngspice-45).

What is deliberately NOT here: ITRIP/DIAG level-band behavior (internal
comparators of a gated datasheet — bench-only, see ISSUES I6), whole-board
simulation (module-level black boxes), and the DRV8263 power stage (use
TI's PSpice/TINA models if that becomes necessary).

## stop_chain.cir — ISSUES I4

STOP chain with the NC switch opening (with bounce), swept over permit
states — review 2026-11-01 showed **all-permits-LOW is the worst case**
(four R7+R8 paths load the open chain toward ground; with the original
10 k pull-up it sat at 2.388 V, *below* V_IH 2.475 V). **Fix: R10 pull-up
10 k → 3.3 k.** Results with 3.3 k: permits high → 3.30 V; one high →
3.02 V; **all low → 2.93 V (≥ 2.6 V criterion, ~0.46 V above V_IH)**;
V_IH crossed ~1 µs after contact opening. Partial population loads the
chain less, so the 4-board all-low case bounds it. Bounce re-closures pull
the node low again; firmware latches the first non-low sample.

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

Midpoint channel re-ratioed 2026-11-01 to **1 M/220 k** after worst-case
analysis condemned the old 750 k/300 k circuit (bounding 16.8 V fault →
clamp conduction → pin 3.75–3.82 V worst case vs ~3.67 V limit). With a
non-ideal 3V3 rail (10 Ω) and worst-case acquisition (10 pF sample cap
discharged between samples): settles to 1.513 V (−0.2 %), droop 0.15 mV,
and the bounding 16.8 V fault reads **3.015 V with 4.3 nA clamp leakage**
(ideal 3.030 V; ≈3.079 V at worst-direction 1 % tolerances). Note the
fault voltage is below the pin-protection limit but **above the S3's
~2.9 V effective measurement range — firmware must treat it as an
over-range fault code, not an accurate reading** (FIRMWARE.md §5); normal
readings (≤2.38 V) stay in range. Power-off back-feed and reversed-plug
negative injection are NOT covered by this deck — they remain open
qualification items (ISSUES I6).

## bus12_transient.cir — ISSUES I6 (bulk/TVS/regen gate)

Non-sinking 12 V regulator (series diode), 2 µH harness, C1 (ESR modeled
in-branch) + ceramics + P6KE16A TVS; braking returns a net 3 A for 20 ms.
**Pass criterion is the LOWEST attached rating — C1's 25 V electrolytic
(limit 22.5 V), not the carrier's 65 V.** Result: clamps at 17.9 V (PASS
vs 22.5 V) but the TVS absorbs **~1.05 J for this assumed waveform**.
That number is an input to part qualification, not a survival/failure
verdict: adequacy must be judged against the selected part's pulse-power
curve for the REAL measured waveform, duration, temperature and repetition
rate at bring-up (a 600 W/10/1000 µs rating is not a universal joule
limit in either direction). Bulk capacitance
barely changes the energy (220 µF → 1.047 J, 470 µF → 1.018 J).
Conclusion stands: TVS for short spikes only; sustained regen needs a
sinking regulator, a dump resistor, or firmware-bounded braking.
