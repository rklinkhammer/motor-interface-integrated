# Motor interface hardware

Current review/fabrication baseline — 2026-12-07. One carrier board per motor,
with a central ESP32-S3 monitor. The target is a supervised hobby vehicle.

| Current design | Size | Copper |
|---|---|---|
| [Motor Rev D, two layers](motor-board/rev-d-review/README.md) | 100 × 83 mm | 2 oz both sides |
| [Motor Rev D, four layers](motor-board/rev-d-review/four-layer-option/README.md) | 100 × 83 mm | 2 oz outer, 1 oz inner |
| [Monitor Rev B](monitor/rev-b-review/README.md) | 100 × 83 mm | 1 oz both sides |

[Fabrication upload packages and ordering notes](fabrication/2026-12-06/README.md)
are the current manufacturing set. Choose one motor variant for initial assembly.
Saved DRC/ERC/parity checks are clean; assembled operation and thermal performance
remain unverified. Active native KiCad project paths have not changed.

The motor design targets the Pololu #5238 DRV8263H carrier's 3.5 A continuous
capability, subject to real cooling/load checks. C9 mounts directly across the
carrier VM/GND; install the INA226 module upright in a socket. Use each revision's
assembly notes and BOM rather than the old combined root BOM.
Motor J3/J4 preserve the original header pattern and proven connector fit; the
monitor uses custom shared JST-XH/0.1-inch footprints with plated slots.

[System status](../dmotor/docs/system_status.md), [next steps](../dmotor/docs/system_bringup_plan.md),
[bench notes](../dmotor/NOTES.md) and [architecture](../dmotor/DMOTOR_ARCH.md)
are maintained in dmotor. Latest VIN/VM loss and no-motion behavior remain
unexplained; a failed carrier is not confirmed.

[Current power distribution](power-distro/README.md): two series 2S LiPo packs,
30 A main fuse and switch, DROK 12 V buck-boost feeding all four motor boards,
the monitor, and a 5 V / 5 A buck for the Zynq. Exact converter models, battery-sense
wiring, branch protection and regenerative bus behavior remain to be recorded or
checked. Existing power-distribution CAD describes the older proposal.

[Historical boards and documentation](history/2026-12-07/README.md) retain older
review generations. Original Rev A native projects, libraries, `panel/` and
root `bom.csv` remain for comparison/tool dependencies; they are not the current
fabrication or parts selection. Hardware checkpoint: `5d86a2d`.
