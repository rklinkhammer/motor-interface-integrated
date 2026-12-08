#!/usr/bin/env python3
"""Verify the exported KiCad netlist matches circuit-intent.json exactly.

Run from motor-board/:
  kicad-cli sch export netlist --format kicadxml -o netlist.xml monitor-board.kicad_sch
  python3 tools/check_parity.py
"""
import json
import os
import sys
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
intent = json.load(open(os.path.join(HERE, "circuit-intent.json")))

tree = ET.parse(os.path.join(HERE, "netlist.xml"))
nets = {}  # net name -> set of (ref, pin)
for net in tree.getroot().iter("net"):
    name = net.get("name")
    if name.startswith("unconnected-"):
        continue
    name = name.lstrip("/")
    for node in net.iter("node"):
        ref = node.get("ref")
        if ref.startswith("#"):
            continue
        nets.setdefault(name, set()).add((ref, node.get("pin")))

# intent -> net name -> set of (ref, pin); NC pins (None) must appear in no net
want = {}
nc = set()
for ref, pins in intent.items():
    for pin, netname in pins.items():
        if netname is None:
            nc.add((ref, pin))
        else:
            want.setdefault(netname, set()).add((ref, pin))

errors = []
for name, members in sorted(want.items()):
    got = nets.get(name, set())
    if got != members:
        errors.append("net %s:\n  missing: %s\n  extra:   %s"
                      % (name, sorted(members - got), sorted(got - members)))
connected = {n for members in nets.values() for n in members}
for n in sorted(nc):
    if n in connected:
        errors.append("NC pin %s.%s appears connected" % n)
extra_nets = set(nets) - set(want)
if extra_nets:
    errors.append("unexpected nets: %s" % sorted(extra_nets))

if errors:
    print("PARITY FAIL (%d):" % len(errors))
    print("\n".join(errors))
    sys.exit(1)
print("PARITY OK: %d nets, %d pins, %d NC pins verified"
      % (len(want), len(connected), len(nc)))
