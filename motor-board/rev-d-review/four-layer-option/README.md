# Rev D four-layer alternative

Fabrication exports prepared 2026-12-06: [Gerber ZIP packages and order settings](../../../fabrication/2026-12-06/README.md).
Native checks pass; hardware and assembly qualification remains pending.

See the [primary design notes](../README.md) for assembly, jumper settings,
probe pinout, capacitor mounting and unresolved qualification work.

100 x 83 mm; same placement, circuit and non-ground routing as the two-layer
primary. Outer copper 2 oz; two internal GND planes 1 oz; nominal 1.6 mm stack.
The locked main ground trunk is retained. Other ground tracks/vias are replaced
by plane connections. Pads that cannot form adequate thermal spokes use solid
connections and may require more soldering heat.

Open motor-board.kicad_pro in this folder. Native reports and previews are local
in reports/ and exports/. Fabrication exports are linked above.
