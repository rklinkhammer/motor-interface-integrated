#!/usr/bin/env python3
"""Generate bom.csv: combined BOM for one vehicle set (4x motor-board +
1x monitor-board), aggregated from both boards' exported netlists, plus the
off-board system items. Run from the workspace root after refreshing
motor-board/netlist.xml and monitor/netlist.xml.
"""
import csv
import os
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOARDS = [("motor-board", 4), ("monitor", 1)]

OFF_BOARD = [
    ("Pololu DRV8263H carrier #5238", "plugs into motor-board U1 sockets", 4),
    ("Pololu D24V5F5 regulator #2843", "plugs into U2 sockets (4x motor + 1x monitor)", 5),
    ("HiLetgo INA226 module", "plugs into motor-board U3 sockets; remove onboard shunt and I2C pull-ups; set A0 per board (A1=GND)", 4),
    ("ESP32-S3-DevKitC-1 v1.1 (pin exact revision)", "plugs into monitor U1 socket rows; RGB LED shares GPIO38/HB on v1.1, GPIO48 (J2 expansion pin) on the original revision - see ISSUES.md I8", 1),
    ("STOP switch, normally-closed", "in series with the STOP chain", 1),
    ("ARM button, momentary normally-open", "to monitor J8", 1),
    ("Pin header sockets / shunt jumpers", "sockets for all carrier modules; shunts for motor-board JP1 columns; a shunt across pins 9-10 of EVERY unused monitor MON header (STOP-chain loopback for partial motor population)", 1),
]


def read_board(name):
    tree = ET.parse(os.path.join(HERE, name, "netlist.xml"))
    comps = {}
    for c in tree.getroot().iter("comp"):
        ref = c.get("ref")
        val = c.find("value").text or ""
        fp = c.find("footprint").text or ""
        comps[ref] = (val, fp)
    return comps


def main():
    agg = {}
    for board, mult in BOARDS:
        for ref, (val, fp) in sorted(read_board(board).items()):
            key = (val, fp)
            e = agg.setdefault(key, {"refs": {}, "qty": 0})
            e["refs"].setdefault(board, []).append(ref)
            e["qty"] += mult
    out = os.path.join(HERE, "bom.csv")
    with open(out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Qty (vehicle set)", "Value", "Footprint",
                    "References (per board)", "Notes"])
        for (val, fp), e in sorted(agg.items(), key=lambda kv: (-kv[1]["qty"], kv[0][0])):
            refs = "; ".join("%s: %s" % (b, ",".join(r))
                             for b, r in sorted(e["refs"].items()))
            note = ""
            if "motor-board" in e["refs"]:
                note = "motor-board refs x4 boards"
            w.writerow([e["qty"], val, fp, refs, note])
        w.writerow([])
        w.writerow(["", "OFF-BOARD / PLUG-IN ITEMS", "", "", ""])
        for item, note, qty in OFF_BOARD:
            w.writerow([qty, item, "", "", note])
    n = sum(e["qty"] for e in agg.values())
    print("wrote bom.csv: %d line items, %d placed components per vehicle set"
          % (len(agg), n))


if __name__ == "__main__":
    main()
