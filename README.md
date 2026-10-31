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
| [motor-board/](motor-board/) | Per-motor PCB: **rev A schematic (ERC/parity-clean) + routed 3.5×3 in 2-layer PCB (0 DRC errors, 0 unconnected)** |
| [monitor/](monitor/) | Central monitor/protection module: **rev A schematic + routed 3.5×3 in PCB (0 DRC violations, 0 unconnected)**, MON connections 2 per side |
| [libraries/](libraries/) | Retained footprint libraries (Pololu carrier, interface parts) |
| `Modular.kicad_sym`, `Rails.kicad_sym` | Retained symbol libraries |
| [candidates/](candidates/), [quotes/](quotes/) | Historical material for the archived designs |
| [archive/](archive/) | All previous design generations |

No KiCad project exists at the root. `motor-board/` contains its own KiCad
project with project-local `sym-lib-table` (generated `MotorBoard.kicad_sym`)
and `fp-lib-table` referencing `${KIPRJMOD}/../libraries`.

## Status

`motor-board/motor-board.kicad_sch` (rev A) is generated and validates: ERC 0
violations, netlist parity verified against its `circuit-intent.json`. The
PCB is **routed and DRC-clean (0 violations, 0 unconnected)** on a 3.5 × 3
inch 2-layer outline with GND pours both sides, the 2 mm motor/12 V path rule
passing, and a completed silkscreen pass.
Fabrication stackup review and electrical/thermal validation are pending.
`monitor/monitor-board.kicad_sch` (rev A) validates (ERC 0, parity OK) and its
PCB is routed and DRC-clean (0 violations, 0 unconnected; DevKitC footprint
geometry verification pending). Nothing is released; the archived two-motor
board is superseded, not qualified.
