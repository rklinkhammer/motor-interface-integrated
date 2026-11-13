# Hardware issue navigation — current system register

Updated 2026-11-12. The authoritative current register for **Zybo + one monitor +
one motor board** is [dmotor current issues](../dmotor/docs/open_issues.md).
It includes both relevant implemented fixes and remaining assembled-board checks.
Do not interpret old “FIRMWARE” labels as implemented/qualified firmware.

The full former register is preserved verbatim in the
[dated archive](../dmotor/docs/archive/workspace-reconciliation-2026-11-12/motor-interface-integrated/ISSUES.md).
Manufacturing/order history and superseded design discussions are historical;
current test steps are in the [bring-up plan](../dmotor/docs/system_bringup_plan.md).

Legacy headings below preserve existing deep links; their historical status words
are not new gate dispositions. Follow the mapped current entries.

## I1 — nFAULT idles at 5 V into a non-5V-tolerant ESP32 input — CLOSED (fixed 2026-10-30)

I1: implemented 3V3 fix; verify assembled nFAULT/VDD/SLEEP under U07.

## I2 — INA226 addressing — CLOSED (battery module removed 2026-10-31)

I2: address design resolved; actual single-board straps/address under H02/U06.

## I3 — I2C bus across four 0.5 m harnesses — MITIGATED, still GATED (low)

I3: harness/pull-up loading remains H02; full four-board load deferred.

## I4 — STOP chain semantics and transient margin — FIRMWARE (corrected 2026-10-31)

I4: STOP pull-up fix implemented; actual STOP/bounce/partial-population under H03.

## I5 — MON harness unplug leaves monitor inputs floating — FIRMWARE (low)

I5: missing-board/floating-input handling remains H02/U06.

## I6 — Fabrication gates — PHYSICAL-FIT ITEMS CLEARED (builder, 2026-11-02)

I6: fabrication history archived; ITRIP/DIAG, encoder regulator, shunt calibration, ADC backfeed and power qualification remain H01/H04/H05/U06.

## I7 — Companion work not in this repo — OPEN (dmotor side)

I7: old claim that HB RTL is absent is superseded; implementation exists and Zybo hb10 detection passed. Electrical qualification U07, operational firmware/recovery U02–U06 remain open.

## I8 — ESP32-S3-DevKitC-1 revision — RESOLVED to revision-agnostic (2026-11-02)

I8: GPIO21 PCB HB fix retained; actual module variant check H06.

## I9 — Balance-lead parallel current paths — CLOSED (fixed 2026-11-01)

I9: pin3-only balance fix retained; assembled continuity and backfeed H04.

## I10 — Watchdog + HALT permit gate — ADDED (2026-11-01)

I10: watchdog/HALT gate implemented; actual supervisor/timeout/recovery qualification H03.
