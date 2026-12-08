# Current power distribution — reported wiring

Updated 2026-12-07 from the owner's description. This is the current wiring
baseline, not a claim of measured converter capacity or completed load testing.

```text
Two 2S LiPo packs in series (4S total)

Battery + --> 30 A fuse --> heavy-duty master switch --> DROK IN+
Battery - -------------------------------------------> DROK IN-

DROK buck-boost converter (reported rating: 20 A / 240 W)
                           regulated 12 V output
                                    |
                           12 V distribution matrix
                                    |
                 +------------------+-------------------+
                 |                  |                   |
        Four motor boards      Monitor board     DC/DC buck converter
        separate 12 V feeds     12 V supply        5 V output, rated 5 A
                                                        |
                                                    Zynq board
```

The positive side of the series battery string passes through the 30 A fuse and
master switch before the DROK input. Battery negative connects directly to the
DROK input negative. Both the monitor and the Zynq's 5 V converter now take their
supply from the regulated 12 V distribution, rather than separate raw-battery
branches in the older schematic.

The diagram shows positive power paths. Load returns must connect to their
respective converter output negatives; exact return routing and input/output
isolation of the purchased modules have not yet been recorded. Motor supply
returns must not rely on signal-harness ground wires.

## Recorded equipment and unresolved details

| Item | Current information |
|---|---|
| Battery | Two 2S LiPo packs connected in series |
| Main protection/disconnect | 30 A fuse followed by heavy-duty switch on battery positive |
| Main converter | DROK buck-boost, advertised 20 A / 240 W, set to 12 V; exact model not recorded |
| Distribution | Four motor-board feeds, one monitor feed, one 5 V converter feed |
| Logic converter | DC/DC buck, 5 V output, advertised 5 A; exact model not recorded |
| Branch protection / wiring | Individual branch fuses, wire gauges, terminal ratings and return layout not specified |
| Battery sensing | Connection of monitor J10/J11 to the series midpoint/full battery not yet confirmed |
| Regeneration | Converter reverse-energy behavior and any installed bus clamp not yet confirmed |

Supplying the monitor with regulated 12 V does not itself provide raw battery
voltage measurement. Its separate battery-sense wiring must be recorded before
battery monitoring can be treated as operational. If those sense leads remain
connected upstream of the switch, opening the switch does not disconnect them.

All motor and logic supplies share the DROK's 12 V output. Bus disturbances can
therefore affect the monitor and Zynq as well as the motors. Actual bus behavior
during starts/stops and 5 V stability under load remain bring-up checks. The stated
converter ratings are not measurements of continuous capacity in this installation.
The 30 A main fuse is recorded as installed; branch-wire protection has not been
established from its value alone.

## Older design retained for reference

The existing [KiCad project](power-distro.kicad_pro),
[root schematic](power-distro.kicad_sch), exports, BOMs and generator intent files
still describe the **older proposed distribution**, including raw-battery monitor
power, a separate raw-fed 5 V supply and an optional surge subassembly. They have
not been redrawn to match this reported wiring and are not the as-wired reference.

[Previous README and assembly notes](../history/2026-12-07/power-distribution-before-wiring-update/)
are preserved verbatim with hashes. The [motor-bus surge design](motor-bus.md) and
[breadboard instructions](breadboard/BUILD.md) are historical proposals; no claim
is made that their reverse blocker, precharge, capacitor bank, brake resistor or
branch fuses are fitted to the current system. Rev D motor boards do not claim
local TVS protection. Their carrier-mounted C9 remains part of the motor assembly.

See [project status](../../dmotor/docs/system_status.md) and
[next steps](../../dmotor/docs/system_bringup_plan.md) for staged bring-up.
