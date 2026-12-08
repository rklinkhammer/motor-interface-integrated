# Motor interface — per-motor PCB restart (2026-10-30)

The previous routed two-motor board is **archived unchanged** in
[archive/2026-10-30-before-per-motor-restart/](archive/2026-10-30-before-per-motor-restart/)
with a SHA-256 manifest. This workspace now targets a restarted architecture:

- **One DRV8263H carrier per PCB** — four identical small motor boards.
- **One central microcontroller (ESP32-S3 recommended)** performs all fault
  detection, protection policy, arming and monitoring, and provides the
  heartbeat (HB) to the Zynq. The LM393 comparators, LM4040 reference, MCP130
  supervisor, HCT arm-latch logic and the optocoupled two-board peer interlock
  are all eliminated.
- **Monitoring collapses into the microcontroller and I2C devices**: one
  INA226 + shunt per motor board (hardware ALERT replaces the comparator
  function) plus a battery-feed INA226; IPROPI from each carrier also routes
  to microcontroller ADC inputs.
- Hardware-intrinsic protection remains: the DRV8263's on-chip OCP / ITRIP
  current regulation / thermal shutdown / UVLO, plus passive fail-safe
  defaults (DRVOFF pulled up = coast whenever the controller is absent,
  unpowered or in reset; NC STOP hardwired into the DRVOFF permit return).

The governing requirements and safety re-evaluation live in the dmotor
repository: `dmotor/DMOTOR_CONTROL.md`. Read it before schematic work.

## Workspace layout

| Path | Content |
|---|---|
| [motor-board/](motor-board/) | Per-motor PCB: **rev A schematic (ERC/parity-clean) + routed 100×75 mm 2-layer PCB (0 DRC errors, 0 unconnected)** |
| [monitor/](monitor/) | Central monitor/protection module: **rev A schematic + routed 100×75 mm PCB (0 DRC violations, 0 unconnected)**, MON connections 2 per side |
| [panel/](panel/) | **Two V-cut fabrication panels, both DRC clean with gerber zips:** 2×3 vehicle set (210 × 235 mm: 5× motor incl. spare + 1× monitor) and **2×1 "duo" (210 × 85 mm: 1× motor + 1× monitor)** for small orders/replacements |
| [bom.csv](bom.csv) | Combined vehicle-set BOM: 4× motor-board + 1× monitor placed parts + off-board/plug-in items |
| [sim/](sim/) | **ngspice decks + runner** for the simulatable gates: STOP-chain transient (I4), I2C rise (I3), ADC front end, BUS12 regen/TVS energy (I6) — results in [sim/README.md](sim/README.md) |
| [tools/](tools/) | Workspace tools: `gen_bom.py`, `make_panel.py` (kikit) |
| [libraries/](libraries/) | Retained footprint libraries (Pololu carrier, interface parts) |
| `Modular.kicad_sym`, `Rails.kicad_sym` | Retained symbol libraries |
| [candidates/](candidates/), [quotes/](quotes/) | Historical material for the archived designs |
| [archive/](archive/) | All previous design generations |

No KiCad project exists at the root. `motor-board/` contains its own KiCad
project with project-local `sym-lib-table` (generated `MotorBoard.kicad_sym`)
and `fp-lib-table` referencing `${KIPRJMOD}/../libraries`.

## Fabrication panel and BOM

`tools/make_panel.py` (kikit 1.8.1) builds
[panel/dmotor-panel.kicad_pcb](panel/dmotor-panel.kicad_pcb): **two V-cut panels with 5 mm rails**: the 2×3
vehicle set (210 × 235 mm), carrying one full vehicle set —
four motor-boards plus the monitor — with a fifth motor-board filling the
sixth cell as a spare (both designs share the 100 × 75 mm outline, so all
V-cuts run the full panel). Panel DRC: 0 violations, 0 unconnected; the
per-board custom rules (2 mm motor/12 V track widths)
are preserved on the panel. Gerbers + drill:
[panel/dmotor-panel-gerbers.zip](panel/dmotor-panel-gerbers.zip);
previews: [panel/dmotor-panel-top.svg](panel/dmotor-panel-top.svg),
[panel/dmotor-panel-duo-top.svg](panel/dmotor-panel-duo-top.svg). The **duo
panel (dmotor-panel-duo, 210 × 85 mm: 1× motor + 1× monitor)** serves small
orders and replacements; each panel ships its own gerber zip + FAB-NOTES.
The ZIP includes the **Cmts.User scoring gerber + FAB-NOTES.txt** (V-cut
coordinates, copper weight); regenerate the package with
`tools/export_panel.sh`. For the **separate promo-order route**,
`tools/export_boards.sh` writes per-board packages:
[motor-board/motor-board-gerbers.zip](motor-board/motor-board-gerbers.zip)
and [monitor/monitor-board-gerbers.zip](monitor/monitor-board-gerbers.zip)
(single 100 × 75 boards, no V-cuts, FAB-NOTES inside).

`tools/gen_bom.py` writes [bom.csv](bom.csv): 49 line items, 190 placed
components per vehicle set, plus the off-board/plug-in items (Pololu
carriers, HiLetgo INA226 modules, ESP32-S3-DevKitC-1, ARM/STOP switches,
sockets/shunts). Each line carries a **rating** (resistor wattage — all
axials dissipate <3 mW, so 1/4 W DIN0207 metal film is ample; the
deliberate exceptions are the 3 W shunt and 0.5 W trimmer — plus cap
voltages and connector current ratings), **candidate manufacturers**, and a
**purchase link** (DigiKey keyword searches, Pololu/Amazon where
appropriate).

**Fabrication status: cleared to order (2026-11-02).** All physical-fit
gates were verified against parts on hand (ISSUES.md I6); remaining issue-
register items are assembly/bring-up gates, not fab blockers.

## Status

`motor-board/motor-board.kicad_sch` (rev A) is generated and validates: ERC 0
violations, netlist parity verified against its `circuit-intent.json`. The
PCB is **routed and DRC-clean (0 violations, 0 unconnected)** on a 100 × 75 mm 2-layer outline with GND pours both sides, the 2 mm motor/12 V path rule
passing, and a completed silkscreen pass.
Fabrication stackup review and electrical/thermal validation are pending.
`monitor/monitor-board.kicad_sch` (rev A) validates (ERC 0, parity OK) and its
PCB is routed and DRC-clean (0 violations, 0 unconnected; DevKitC footprint
geometry verification pending). Nothing is released; the archived two-motor
board is superseded, not qualified.

## Power distribution prototype

[power-distro](power-distro/README.md) contains the editable KiCad LiPo-to-Zybo/monitor/four-motor-board circuit,
including through-hole surge-clamp and fused distribution, BOM, manual precharge/staged-startup procedure and
validation evidence. Circuit/ERC checked; not routed or hardware qualified.
