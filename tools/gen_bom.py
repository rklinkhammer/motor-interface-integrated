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
    ("Pololu DRV8263H carrier #5238", "plugs into motor-board U1 sockets", 4,
     "Pololu", "https://www.pololu.com/product/5238"),
    ("HiLetgo INA226 module", "plugs into motor-board U3 sockets; remove onboard shunt and I2C pull-ups; set A0 per board (A1=GND)", 4,
     "HiLetgo (Amazon brand); any INA226 breakout with same pin order", "https://www.amazon.com/s?k=HiLetgo+INA226"),
    ("ESP32-S3-DevKitC-1 (v1.0 or v1.1 - revision-agnostic since HB moved to GPIO21)", "plugs into monitor U1 socket rows; the RGB-LED DIN (GPIO48 v1.0 / GPIO38 v1.1) lands on J2 spares either way - see ISSUES.md I8", 1,
     "Espressif", "https://www.digikey.com/en/products/result?keywords=ESP32-S3-DevKitC-1"),
    ("STOP switch, normally-closed", "in series with the STOP chain", 1,
     "E-Switch / NKK / Honeywell (panel mount, NC, >=0.1 A)", ""),
    ("ARM button, momentary normally-open", "to monitor J8", 1,
     "E-Switch / NKK / Omron (panel mount, momentary NO)", ""),
    ("Pin header sockets / shunt jumpers", "sockets for all carrier modules; shunts for motor-board JP1 columns; a shunt across pins 9-10 of EVERY unused monitor MON header (STOP-chain loopback for partial motor population)", 1,
     "Sullins / Harwin / Amphenol", "https://www.digikey.com/en/products/result?keywords=PPPC081LFBN-RC"),
]

# value -> (rating, candidate manufacturers, purchase link). Axial resistor
# dissipations are all <3 mW (worst: I2C/DRVOFF pull-ups ~2.5 mW), so 1/4 W
# is ample everywhere; DIN0207 metal films are typically rated 0.4-0.6 W.
# High-value divider resistors see <=17 V, far under the 0207's 250-350 V
# working-voltage rating.
_RMFR = "Yageo MF0207 / Vishay MRS25 / KOA MF1/4DC"
_DK = "https://www.digikey.com/en/products/result?keywords="


def _res(mpn, extra=""):
    return ("1/4 W min (diss. <3 mW)" + extra, _RMFR, _DK + mpn)


PART_INFO = {
    "100": _res("MF0207FTE52-100R"),
    "1k": _res("MF0207FTE52-1K"),
    "4.7k": _res("MF0207FTE52-4K7"),
    "6.8k 1%": _res("MF0207FTE52-6K8"),
    "DNP: 6.8k 1% at D03b": _res("MF0207FTE52-6K8"),
    "9.1k 1%": _res("MF0207FTE52-9K1"),
    "10k": _res("MF0207FTE52-10K"),
    "100k": _res("MF0207FTE52-100K"),
    "100k 1%": _res("MF0207FTE52-100K"),
    "165k 1%": _res("MF0207FTE52-165K"),
    "220k 1%": _res("MF0207FTE52-220K", "; sees <=14 V (350 V rated)"),
    "1M 1%": _res("MF0207FTE52-1M", "; sees <=17 V (350 V rated)"),
    "5m 3W Ohmite 13FR005E":
        ("3 W (worst ~0.5 W at the 10 A default chop; ~80 mW at the ~3.9 A "
         "D03b target)", "Ohmite", _DK + "13FR005E"),
    "100k 25-turn 3296W":
        ("0.5 W rating (diss. ~uW)", "Bourns 3296W-1-104LF",
         _DK + "3296W-1-104LF"),
    "100n": ("50 V min ceramic", "KEMET C320C104K5R5TA / TDK FK series",
             _DK + "C320C104K5R5TA"),
    "10n": ("50 V min ceramic", "KEMET C320C103K5R5TA / TDK FK series",
            _DK + "C320C103K5R5TA"),
    "10u 25V": ("25 V electrolytic (max rail 16.8 V)",
                "Panasonic ECA-1EM100 / Nichicon UVR class (verify D5/P2 fit)",
                _DK + "ECA-1EM100"),
    "220u 25V": ("25 V electrolytic (12 V rail); characterize 220-470 uF per ISSUES I6",
                 "Panasonic ECA / Nichicon UVR class (verify D10/P5 fit)",
                 _DK + "ECA-1EM221"),
    "330n": ("50 V min ceramic", "KEMET C320C334K5R5TA / TDK FK series",
             _DK + "C320C334K5R5TA"),
    "DNP: P6KE16A TVS (char.)":
        ("400 W TVS, Vrwm 13.6 V; DNP until transient characterization (I6)",
         "Littelfuse / STMicro / Vishay P6KE16A", _DK + "P6KE16A"),
    "MAX706RCPA+": ("DIP-8 supervisor, 2.63 V threshold (3.3 V rail), WDT 1.6 s typ / 2.25 s max; VERIFY pinout+WDI VIH on receipt (I10). "
                    "LIFECYCLE: MAX706RCPA+ is OBSOLETE (builder has stock); ACTIVE pin-compatible drop-in = ADM706RANZ (PDIP-8, same threshold/WDT)",
                    "MAX706RCPA+ (obsolete, from stock) / ADM706RANZ (active)",
                    _DK + "ADM706RANZ"),
    "4x100k bussed (4605X-101-104LF)": ("SIP-5 bussed array, pin 1 common",
                                        "Bourns 4605X-101-104LF",
                                        _DK + "4605X-101-104LF"),
    "3.3k": _res("MF0207FTE52-3K3"),
    "SN74HC08N": ("DIP-14 quad AND, 2-6 V", "Texas Instruments SN74HC08N",
                  _DK + "SN74HC08N"),
    "100u 25V": ("25 V electrolytic (12 V rail); see ISSUES I6 bulk-cap note",
                 "Panasonic ECA / Nichicon UVR class (verify D8/P3.5 fit)",
                 _DK + "ECA-1EM101"),
    "1N4148": ("100 V / 200 mA (clamp duty ~uA)",
               "onsemi / Vishay / Diotec", _DK + "1N4148"),
    "2N3904": ("TO-92, 200 mA (drives ~0.5 mA)",
               "onsemi 2N3904BU / Diotec", _DK + "2N3904BU"),
    "CD4050BE": ("DIP-16, 3-18 V", "Texas Instruments CD4050BE",
                 _DK + "CD4050BE"),
    "L7805CV": ("TO-220, <=0.7 W here (encoder load gate, ISSUES I6)",
                "ST L7805CV / onsemi MC7805CT", _DK + "L7805CV"),
    "R-78E5.0-0.5": ("500 mA, 7-28 V in",
                     "RECOM R-78E5.0-0.5 (alt: Traco TSR 1-2450, CUI "
                     "VXO7805-1000 - same SIP-3 footprint)",
                     _DK + "R-78E5.0-0.5"),
    "Pololu 5238": ("65 V / ~3.5 A continuous carrier", "Pololu #5238",
                    "https://www.pololu.com/product/5238"),
    "HiLetgo INA226 module (shunt removed)":
        ("36 V bus max", "HiLetgo (Amazon)",
         "https://www.amazon.com/s?k=HiLetgo+INA226"),
    "ESP32-S3-DevKitC-1 (radios disabled)":
        ("socket rows for the module", "Espressif (module off-board)",
         _DK + "ESP32-S3-DevKitC-1"),
    "12V IN (regulated)": ("Phoenix MKDS 5/2-9,52: 32 A/pole",
                           "Phoenix Contact 1714971", _DK + "1714971"),
    "MOTOR: M+ M- 5V GND QA QB": ("Phoenix MKDS 1,5/6-5,08: 13.5 A/pole",
                                  "Phoenix Contact 1710726 (1715093 was wrong: that is MKDS 1,5/10)", _DK + "1710726"),
    "BATTERY PWR: VBAT+ GND": ("Phoenix MKDS 1,5/2-5,08: 13.5 A/pole (verified)",
                               "Phoenix Contact 1715022", _DK + "1715022"),
    "GND": ("wire loop test point", "Keystone 5010/5011 (or resistor-leg loop)",
            _DK + "keystone+5011"),
    "ITRIP": ("wire loop test point", "Keystone 5010/5011 (or resistor-leg loop)",
              _DK + "keystone+5011"),
}
# generic fallbacks by footprint fragment
FP_INFO = [
    ("PinHeader_2.54mm", ("", "Sullins PRPC/PRPN breakaway (cut to length)",
                          _DK + "PRPC040SAAN-RC")),
    ("JST_XH", ("", "JST B3B-XH-A", _DK + "B3B-XH-A")),
]


def part_info(val, fp):
    if val in PART_INFO:
        return PART_INFO[val]
    for frag, info in FP_INFO:
        if frag in fp:
            return info
    return ("", "", "")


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
                    "References (per board)", "Notes", "Rating",
                    "Candidate manufacturers", "Purchase link"])
        for (val, fp), e in sorted(agg.items(), key=lambda kv: (-kv[1]["qty"], kv[0][0])):
            refs = "; ".join("%s: %s" % (b, ",".join(r))
                             for b, r in sorted(e["refs"].items()))
            note = ""
            if "motor-board" in e["refs"]:
                note = "motor-board refs x4 boards"
            rating, mfr, link = part_info(val, fp)
            w.writerow([e["qty"], val, fp, refs, note, rating, mfr, link])
        w.writerow([])
        w.writerow(["", "OFF-BOARD / PLUG-IN ITEMS", "", "", "", "", "", ""])
        for item, note, qty, mfr, link in OFF_BOARD:
            w.writerow([qty, item, "", "", note, "", mfr, link])
    n = sum(e["qty"] for e in agg.values())
    print("wrote bom.csv: %d line items, %d placed components per vehicle set"
          % (len(agg), n))


if __name__ == "__main__":
    main()
