# Four-layer review alternative

Open `motor-board.kicad_pro` in this folder. This is the alternative to the
[two-layer primary and full design notes](../README.md).

100 x 95 mm; identical component placement, circuit, mounting holes, J3/J4 and
non-GND routing. Stack proposal: 2 oz outer copper, two 1 oz internal ground
planes, nominal 1.6 mm total. Ground tracks/vias were replaced by internal plane
connections. Three additional outer-layer starved thermals use solid pad
connections; these pads may require more soldering heat.

Native DRC: zero violations, zero unconnected items, zero schematic-parity
issues. The shared schematic passes ERC. Reports and previews are local in
`reports/` and `exports/`. Bottom previews are mirrored to show the underside.

Review only: confirm fabricator stackup, current/thermal performance, connector
and module fit, and transient protection before manufacturing. D1/D2 remain DNP
provisions, not qualified TVS protection. See the primary README for jumper
settings, debug-header pinout, mode selection and unresolved bench checks.
