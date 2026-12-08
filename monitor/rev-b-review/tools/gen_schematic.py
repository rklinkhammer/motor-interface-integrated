#!/usr/bin/env python3
"""Generate monitor-board.kicad_sch (rev A) and circuit-intent.json.

Central monitor/protection module per monitor/README.md and
dmotor/DMOTOR_CONTROL.md: ESP32-S3-DevKitC-1 on socket rows, D24V5F5 battery
regulator, battery INA226 module with off-board shunt sense, per-pack battery
dividers with ADC protection, four motor-board MON harness headers, Zynq
HB/HALT/UART header, ARM button and STOP-chain termination.
Flat single sheet, embedded symbols, label/power-symbol connectivity.
"""
import json
import os
import uuid

OUT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT_UUID = "b3d1c8e4-7a16-4c2f-8d2a-41f7b5a9e602"
PROJECT = "monitor-board"
POWER_NETS = {"GND", "+5V", "+3V3", "VBAT"}
STUB = 3.81


def u():
    return str(uuid.uuid4())


LIBW = {}
LIBH = {}
CUR = None


def sym(name, w, h):
    global CUR
    LIBW[name] = w
    LIBH[name] = h
    CUR = name


def box_pins(left, right, top=(), bottom=()):
    pins = []
    for num, name, y, et in left:
        pins.append((num, name, -LIBW[CUR] - 2.54, y, 0, et))
    for num, name, y, et in right:
        pins.append((num, name, LIBW[CUR] + 2.54, y, 180, et))
    for num, name, x, et in top:
        pins.append((num, name, x, LIBH[CUR] + 2.54, 270, et))
    for num, name, x, et in bottom:
        pins.append((num, name, x, -LIBH[CUR] - 2.54, 90, et))
    return pins


SYMS = {}

# ESP32-S3-DevKitC-1: pins 1-22 left row top-to-bottom, 23-44 right row
# top-to-bottom, matching the custom footprint.
_LN = ["3V3", "3V3", "RST", "GPIO4", "GPIO5", "GPIO6", "GPIO7", "GPIO15",
       "GPIO16", "GPIO17", "GPIO18", "GPIO8", "GPIO3", "GPIO46", "GPIO9",
       "GPIO10", "GPIO11", "GPIO12", "GPIO13", "GPIO14", "5V", "GND"]
_RN = ["GND", "GPIO43/TX", "GPIO44/RX", "GPIO1", "GPIO2", "GPIO42", "GPIO41",
       "GPIO40", "GPIO39", "GPIO38", "GPIO37", "GPIO36", "GPIO35", "GPIO0",
       "GPIO45", "GPIO48", "GPIO47", "GPIO21", "GPIO20/D-", "GPIO19/D+",
       "GND", "GND"]
_ET = {"5V": "power_in", "GND": "passive", "RST": "input"}
sym("ESP32S3_DevKitC", 17.78, 30.48)
SYMS["ESP32S3_DevKitC"] = dict(
    ref="U", w=17.78, h=30.48,
    pins=box_pins(
        left=[(str(i + 1), _LN[i], 26.67 - i * 2.54,
               ("power_out" if i == 0 else "passive") if _LN[i] == "3V3" else
               _ET.get(_LN[i], "bidirectional")) for i in range(22)],
        right=[(str(i + 23), _RN[i], 26.67 - i * 2.54,
                _ET.get(_RN[i], "bidirectional")) for i in range(22)]))

sym("VREG78", 10.16, 5.08)
SYMS["VREG78"] = dict(
    ref="U", w=10.16, h=5.08,
    pins=box_pins(left=[("1", "IN", 1.27, "power_in")],
                  right=[("3", "OUT", 1.27, "power_out")],
                  bottom=[("2", "GND", 0.0, "passive")]))

# MAX705/706-family supervisor, DIP-8. PINOUT CORRECTED 2026-11-01 after
# review: pin 7 = ~RESET, pin 8 = ~WDO (the first cut had them swapped,
# which would have left the watchdog output unconnected). VERIFY pinout,
# lifecycle and WDI threshold against the received part (ISSUES.md I10).
sym("MAX706", 12.7, 11.43)
SYMS["MAX706"] = dict(
    ref="U", w=12.7, h=11.43,
    pins=box_pins(
        left=[("1", "~MR", 8.89, "input"), ("2", "VCC", 3.81, "power_in"),
              ("3", "GND", -1.27, "passive"), ("4", "PFI", -6.35, "input")],
        right=[("7", "~RST", 8.89, "output"), ("8", "~WDO", 3.81, "output"),
               ("6", "WDI", -1.27, "input"), ("5", "~PFO", -6.35, "output")]))

sym("HC08", 12.7, 19.05)
SYMS["HC08"] = dict(
    ref="U", w=12.7, h=19.05,
    pins=box_pins(
        left=[("1", "1A", 16.51, "input"), ("2", "1B", 13.97, "input"),
              ("4", "2A", 11.43, "input"), ("5", "2B", 8.89, "input"),
              ("10", "3A", 6.35, "input"), ("9", "3B", 3.81, "input"),
              ("12", "4A", 1.27, "input"), ("13", "4B", -1.27, "input"),
              ("14", "VCC", -6.35, "power_in"), ("7", "GND", -8.89, "passive")],
        right=[("3", "1Y", 15.24, "output"), ("6", "2Y", 10.16, "output"),
               ("8", "3Y", 5.08, "output"), ("11", "4Y", 0.0, "output")]))

sym("RN_SIP5", 7.62, 7.62)
SYMS["RN_SIP5"] = dict(
    ref="RN", w=7.62, h=7.62,
    pins=box_pins(
        left=[("1", "COM", 5.08, "passive"), ("2", "R1", 2.54, "passive"),
              ("3", "R2", 0.0, "passive"), ("4", "R3", -2.54, "passive"),
              ("5", "R4", -5.08, "passive")],
        right=[]))

SYMS["2N3904"] = dict(ref="Q", w=2.54, h=5.08,
                      pins=[("2", "B", -5.08, 0.0, 0, "input"),
                            ("1", "E", 2.54, -5.08, 90, "passive"),
                            ("3", "C", 2.54, 5.08, 270, "open_collector")])

sym("INA226_HiLetgo", 10.16, 11.43)
SYMS["INA226_HiLetgo"] = dict(
    ref="U", w=10.16, h=11.43,
    pins=box_pins(
        left=[("1", "VCC", 8.89, "power_in"), ("2", "GND", 6.35, "passive"),
              ("3", "SDA", 3.81, "bidirectional"), ("4", "SCL", 1.27, "input"),
              ("5", "ALE", -1.27, "open_collector"), ("6", "VBUS", -3.81, "passive"),
              ("7", "IN-", -6.35, "passive"), ("8", "IN+", -8.89, "passive")],
        right=[]))

for n in (2, 3, 6, 10):
    sym("Conn_1x%02d" % n, 5.08, max((n * 2.54) / 2, 2.54))
    SYMS["Conn_1x%02d" % n] = dict(
        ref="J", w=5.08, h=max((n * 2.54) / 2, 2.54),
        pins=box_pins(left=[(str(i + 1), str(i + 1), ((n - 1) * 1.27) - i * 2.54, "passive")
                            for i in range(n)], right=[]))

sym("Conn_2x07", 5.08, 8.89)
SYMS["Conn_2x07"] = dict(
    ref="J", w=5.08, h=8.89,
    pins=box_pins(
        left=[(str(2 * i + 1), str(2 * i + 1), 7.62 - i * 2.54, "passive")
              for i in range(7)],
        right=[(str(2 * i + 2), str(2 * i + 2), 7.62 - i * 2.54, "passive")
               for i in range(7)]))

for nm in ("R", "C", "CP"):
    SYMS[nm] = dict(ref=nm[0], w=1.016 if nm == "R" else 1.27, h=2.54,
                    pins=[("1", "~", 0.0, 3.81, 270, "passive"),
                          ("2", "~", 0.0, -3.81, 90, "passive")])

SYMS["D"] = dict(ref="D", w=1.27, h=2.54,
                 pins=[("1", "K", 0.0, 3.81, 270, "passive"),
                       ("2", "A", 0.0, -3.81, 90, "passive")])

for pw in POWER_NETS:
    SYMS[pw] = dict(ref="#PWR", power=True, w=0, h=0,
                    pins=[("1", pw, 0.0, 0.0, 90 if pw == "GND" else 270, "power_in")])
SYMS["PWR_FLAG"] = dict(ref="#FLG", power=True, w=0, h=0,
                        pins=[("1", "pwr", 0.0, 0.0, 270, "power_out")])


def sym_sexpr(name, d):
    ref = d["ref"]
    hide_ref = " (effects (font (size 1 1)) hide)" if d.get("power") else \
        " (effects (font (size 1.3 1.3)))"
    s = ['(symbol "MonitorBoard:%s" (pin_numbers (hide yes)) (pin_names (offset 0.254))'
         ' (exclude_from_sim no) (in_bom %s) (on_board %s)' %
         (name, "no" if d.get("power") else "yes", "no" if d.get("power") else "yes")]
    if d.get("power"):
        s.append(' (power)')
    s.append(' (property "Reference" "%s" (at 0 %.2f 0)%s)' %
             (ref, d["h"] + 4.5, hide_ref))
    s.append(' (property "Value" "%s" (at 0 %.2f 0) (effects (font (size 1 1))))' %
             (name, d["h"] + 2.5))
    s.append(' (property "Footprint" "" (at 0 0 0) (effects (font (size 1 1)) hide))')
    s.append(' (property "Datasheet" "" (at 0 0 0) (effects (font (size 1 1)) hide))')
    s.append(' (symbol "%s_0_1"' % name)
    if d.get("power"):
        if name == "GND":
            s.append(' (polyline (pts (xy 0 0) (xy 0 -1.27)) (stroke (width 0) (type default)) (fill (type none)))')
            s.append(' (polyline (pts (xy -1.27 -1.27) (xy 1.27 -1.27)) (stroke (width 0) (type default)) (fill (type none)))')
            s.append(' (polyline (pts (xy -0.762 -1.778) (xy 0.762 -1.778)) (stroke (width 0) (type default)) (fill (type none)))')
            s.append(' (polyline (pts (xy -0.254 -2.286) (xy 0.254 -2.286)) (stroke (width 0) (type default)) (fill (type none)))')
        elif name == "PWR_FLAG":
            s.append(' (polyline (pts (xy 0 0) (xy 0 1.27) (xy -1.016 1.905) (xy 0 2.54) (xy 1.016 1.905) (xy 0 1.27)) (stroke (width 0) (type default)) (fill (type none)))')
        else:
            s.append(' (polyline (pts (xy 0 0) (xy 0 1.27)) (stroke (width 0) (type default)) (fill (type none)))')
            s.append(' (polyline (pts (xy -1.016 1.27) (xy 1.016 1.27)) (stroke (width 0) (type default)) (fill (type none)))')
    else:
        s.append(' (rectangle (start %.3f %.3f) (end %.3f %.3f) (stroke (width 0.254) (type default)) (fill (type background)))' %
                 (-d["w"], -d["h"], d["w"], d["h"]))
    s.append(')')
    s.append(' (symbol "%s_1_1"' % name)
    for num, nm2, x, y, ang, et in d["pins"]:
        ln = 0 if d.get("power") else 2.54
        hide = ' hide' if d.get("power") and name != "PWR_FLAG" else ''
        s.append(' (pin %s line (at %.2f %.2f %d) (length %.2f)%s'
                 ' (name "%s" (effects (font (size 1 1)))) (number "%s" (effects (font (size 1 1)))))' %
                 (et, x, y, ang, ln, hide, nm2, num))
    s.append(')')
    s.append(')')
    return "".join(s)


FP = {
    "R": "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal",
    "C": "Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P5.00mm",
    "H10": "Review_Connectors:Header_JSTXH_1x10_Shared",
    "H02": "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical",
}

ESP_MAP = {
    # every unused GPIO is brought out on the J2 expansion header; only RST
    # (pin 3) stays unconnected. HB moved GPIO38 -> GPIO21 (2026-11-02) so
    # BOTH RGB-LED DIN pins (GPIO48 on DevKitC v1.0, GPIO38 on v1.1) land on
    # J2 spares - the board is revision-agnostic (ISSUES.md I8)
    "1": "+3V3", "2": "+3V3", "3": ("NC",),
    "4": "IPROPI0", "5": "IPROPI1", "6": "IPROPI2", "7": "IPROPI3",
    "8": "SDA", "9": "SCL", "10": "TXD", "11": "RXD",
    "12": "PERMIT0_CPU", "13": "GPIO3", "14": "GPIO46",
    "15": "PERMIT1_CPU", "16": "PERMIT2_CPU", "17": "PERMIT3_CPU",
    "18": "NFAULT0", "19": "NFAULT1", "20": "NFAULT2",
    "21": "+5V", "22": "GND", "23": "GND",
    "24": "GPIO43", "25": "GPIO44",
    "26": "ADC_FULL", "27": "ADC_MID",
    "28": "NFAULT3", "29": "ARM", "30": "STOP_SENSE",
    "31": "HALT_IN", "32": "GPIO38",
    "33": "GPIO37", "34": "GPIO36", "35": "GPIO35", "36": "GPIO0",
    "37": "GPIO45", "38": "GPIO48", "39": "ALERT", "40": "HB",
    "41": "GPIO20", "42": "GPIO19", "43": "GND", "44": "GND",
}


def mon(n, a, b):
    return {"1": "+3V3", "2": "GND", "3": "SDA", "4": "SCL", "5": "ALERT",
            "6": "NFAULT%d" % n, "7": "PERMIT%d" % n, "8": "IPROPI%d" % n,
            "9": a, "10": b}


COMPONENTS = [
    # power feed from the main battery harness (regulator + bulk only);
    # voltage SENSING comes from the packs' balance connectors (J10/J11)
    ("J1", "Conn_1x02", "BATTERY PWR: VBAT+ GND",
     "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal",
     40, 40, False, {"1": "VBAT", "2": "GND"}),
    # pack balance plugs mate directly (JST-XH 3-pos): pack A (bottom):
    # B- = GND, cell-mid unused, B+ = series midpoint; pack B (top):
    # B- = midpoint, cell-mid unused, B+ = stack top (sense only)
    # SAFETY (2026-11-01 review): exactly ONE conductor lands per balance
    # plug. Landing both midpoint pins (J10.3 + J11.1) or the balance B-
    # (J10.1, duplicating main GND) would create parallel paths around the
    # high-current pack interconnects: if a main connection opened under
    # load, motor current would route through the balance wires. Divider
    # ground reference is the main harness (J1) - readings under-estimate
    # slightly under load (fail-safe direction), exact at rest/calibration.
    ("J10", "Conn_1x03", "PACK A BALANCE: B-(NC) CELL1(NC) B+(MID)",
     "Connector_JST:JST_XH_B3B-XH-A_1x03_P2.50mm_Vertical",
     40, 58, False, {"1": ("NC",), "2": ("NC",), "3": "TAP_MID"}),
    ("J11", "Conn_1x03", "PACK B BALANCE: B-(NC) CELL3(NC) B+(VBAT_SNS)",
     "Connector_JST:JST_XH_B3B-XH-A_1x03_P2.50mm_Vertical",
     60, 58, False, {"1": ("NC",), "2": ("NC",), "3": "VBAT_SNS"}),
    # RECOM R-78E5.0-0.5 SIP-3 switcher (replaced the Pololu D24V5F5 module
    # 2026-10-31 on cost; 7-28 V in covers the 4S 16.8 V peak). Multi-source:
    # Traco TSR 1-2450 / CUI VXO7805 share the 78xx SIP-3 pinout+footprint.
    ("U2", "VREG78", "R-78E5.0-0.5",
     "Converter_DCDC:Converter_DCDC_RECOM_R-78E-0.5_THT",
     85, 42, False, {"1": "VBAT", "2": "GND", "3": "+5V"}),
    ("C1", "CP", "10u 25V", "Capacitor_THT:CP_Radial_D5.0mm_P2.50mm",
     115, 38, False, {"1": "VBAT", "2": "GND"}),
    ("C2", "C", "100n", FP["C"], 130, 38, False, {"1": "VBAT", "2": "GND"}),
    ("C3", "CP", "10u 25V", "Capacitor_THT:CP_Radial_D5.0mm_P2.50mm",
     145, 38, False, {"1": "+5V", "2": "GND"}),
    ("C4", "C", "100n", FP["C"], 160, 38, False, {"1": "+5V", "2": "GND"}),
    ("C5", "C", "100n", FP["C"], 175, 38, False, {"1": "+3V3", "2": "GND"}),

    # per-pack dividers with ADC protection
    ("R1", "R", "1M 1%", FP["R"], 40, 80, False, {"1": "VBAT_SNS", "2": "FULL_DIV"}),
    ("R2", "R", "165k 1%", FP["R"], 55, 80, False, {"1": "FULL_DIV", "2": "GND"}),
    ("R5", "R", "10k", FP["R"], 70, 80, False, {"1": "FULL_DIV", "2": "ADC_FULL"}),
    ("C6", "C", "100n", FP["C"], 85, 80, False, {"1": "ADC_FULL", "2": "GND"}),
    ("D1", "D", "1N4148", "Diode_THT:D_DO-35_SOD27_P7.62mm_Horizontal",
     97, 80, False, {"1": "+3V3", "2": "ADC_FULL"}),
    # Mid divider re-ratioed 2026-11-01 (ADC clamp review): 1M/220k makes
    # the bounding single fault (16.8 V full stack miswired onto TAP_MID)
    # read 3.03 V - inside the ADC range WITHOUT clamp conduction, removing
    # all reliance on diode Vf worst-casing. Normal 8.4 V -> 1.515 V.
    # D2 is now a backup clamp for transients/double-faults only.
    ("R3", "R", "1M 1%", FP["R"], 40, 102, False, {"1": "TAP_MID", "2": "MID_DIV"}),
    ("R4", "R", "220k 1%", FP["R"], 55, 102, False, {"1": "MID_DIV", "2": "GND"}),
    ("R6", "R", "10k", FP["R"], 70, 102, False, {"1": "MID_DIV", "2": "ADC_MID"}),
    ("C7", "C", "100n", FP["C"], 85, 102, False, {"1": "ADC_MID", "2": "GND"}),
    ("D2", "D", "1N4148", "Diode_THT:D_DO-35_SOD27_P7.62mm_Horizontal",
     97, 102, False, {"1": "+3V3", "2": "ADC_MID"}),

    # battery INA226 module + off-board shunt Kelvin sense
    # pull-ups and line series resistors
    ("R7", "R", "4.7k", FP["R"], 120, 80, False, {"1": "+3V3", "2": "SDA"}),
    ("R8", "R", "4.7k", FP["R"], 135, 80, False, {"1": "+3V3", "2": "SCL"}),
    ("R9", "R", "10k", FP["R"], 150, 80, False, {"1": "+3V3", "2": "ALERT"}),
    ("R10", "R", "3.3k", FP["R"], 165, 80, False, {"1": "+3V3", "2": "STOP_SENSE"}),  # 3.3k (was 10k): keeps the open chain >=2.9 V with all permits low loading it (sim/stop_chain.cir)
    ("R11", "R", "10k", FP["R"], 180, 80, False, {"1": "+3V3", "2": "ARM"}),

    ("R12", "R", "100", FP["R"], 120, 102, False, {"1": "HB", "2": "HB_OUT"}),
    ("R13", "R", "100", FP["R"], 135, 102, False, {"1": "HALT_IN_J", "2": "HALT_IN"}),
    ("R14", "R", "100", FP["R"], 150, 102, False, {"1": "TXD", "2": "TXD_OUT"}),
    ("R15", "R", "100", FP["R"], 165, 102, False, {"1": "RXD_IN", "2": "RXD"}),

    # the controller
    ("U1", "ESP32S3_DevKitC", "ESP32-S3-DevKitC-1 (radios disabled)",
     "Motor_Interface:ESP32-S3-DevKitC-1_HeaderRows",
     90, 170, False, ESP_MAP),

    # motor-board MON harness headers (STOP chain daisy-chained through them)
    ("J3", "Conn_1x10", "MON0: 3V3 GND SDA SCL ALERT nF0 PERMIT0 IPROPI0 STOP STOP",
     FP["H10"], 165, 135, False, mon(0, "STOP_SW", "ST01")),
    ("J4", "Conn_1x10", "MON1", FP["H10"], 165, 165, False, mon(1, "ST01", "ST12")),
    ("J5", "Conn_1x10", "MON2", FP["H10"], 165, 195, False, mon(2, "ST12", "ST23")),
    ("J6", "Conn_1x10", "MON3", FP["H10"], 165, 225, False, mon(3, "ST23", "STOP_SENSE")),

    # Zynq PL header and operator controls
    ("J7", "Conn_1x06", "ZYNQ: GND HB HALT TX RX GND",
     "Review_Connectors:Header_JSTXH_1x06_Shared",
     40, 185, False, {"1": "GND", "2": "HB_OUT", "3": "HALT_IN_J",
                      "4": "TXD_OUT", "5": "RXD_IN", "6": "GND"}),
    ("J8", "Conn_1x02", "ARM button (momentary NO, to GND)", FP["H02"],
     40, 210, False, {"1": "ARM", "2": "GND"}),
    ("J9", "Conn_1x02", "STOP switch (NC, in series with chain)", "Review_Connectors:Header_JSTXH_1x02_Shared",
     40, 228, False, {"1": "STOP_SW", "2": "GND"}),

    # Watchdog + HALT permit gate (2026-11-01 review): PERMITs pass through
    # U5 AND gates enabled by ENABLE = (watchdog OK) AND (FPGA HALT not
    # asserted). U3 WDI is fed by HB, which firmware MUST toggle only after
    # a completed monitoring cycle (fresh ADC + I2C data) - a hung
    # application stops HB, the watchdog times out (~1.6 s), ~WDO pulls
    # ENABLE low through D3 and all permits drop without firmware help.
    # Q2 lets the FPGA force coast directly via HALT. Inhibit-only: an
    # unpowered/absent gate or FPGA yields coast via the motor boards'
    # base pull-downs; the STOP chain is untouched.
    # MAX706R: 2.63 V reset threshold (3.3 V system - the original MAX705
    # choice had a 4.65 V threshold and would have held RESET asserted and
    # the watchdog cleared forever at 3.3 V). Watchdog timeout 1.6 s typ,
    # 2.25 s MAX (document worst case). Alternate: ADM706RANZ.
    ("U3", "MAX706", "MAX706RCPA+", "Package_DIP:DIP-8_W7.62mm",
     240, 40, False, {"1": "+3V3", "2": "+3V3", "3": "GND", "4": "GND",
                      "5": ("NC",), "6": "HB", "7": ("NC",), "8": "WDOG"}),
    ("U5", "HC08", "SN74HC08N", "Package_DIP:DIP-14_W7.62mm",
     240, 90, False, {"1": "PERMIT0_CPU", "2": "ENABLE", "3": "PERMIT0",
                      "4": "PERMIT1_CPU", "5": "ENABLE", "6": "PERMIT1",
                      "10": "PERMIT2_CPU", "9": "ENABLE", "8": "PERMIT2",
                      "12": "PERMIT3_CPU", "13": "ENABLE", "11": "PERMIT3",
                      "14": "+3V3", "7": "GND"}),
    ("Q2", "2N3904", "2N3904", "Package_TO_SOT_THT:TO-92_Inline_Wide",
     240, 135, False, {"2": "Q2_B", "1": "GND", "3": "ENABLE"}),
    ("R16", "R", "10k", FP["R"], 262, 135, False, {"1": "HALT_IN", "2": "Q2_B"}),
    ("R17", "R", "100k", FP["R"], 277, 135, False, {"1": "Q2_B", "2": "GND"}),
    # ENABLE is default-LOW (R19 pulldown): only a healthy watchdog drives
    # it high through series R18; Q2 (HALT) can always sink it. An absent/
    # unpowered supervisor therefore yields coast. Note the narrower HALT
    # guarantee: an ASSERTED HALT inhibits; an absent FPGA does not inhibit
    # (but cannot drive PWM either) - documented in ISSUES.md I10.
    ("R18", "R", "10k", FP["R"], 277, 90, False, {"1": "WDOG", "2": "ENABLE"}),
    ("R19", "R", "100k", FP["R"], 292, 135, False, {"1": "ENABLE", "2": "GND"}),
    # defined states for the HC08 inputs while the ESP32 is in reset/hi-Z
    ("RN1", "RN_SIP5", "4x100k bussed (4605X-101-104LF)",
     "Resistor_THT:R_Array_SIP5",
     210, 90, False, {"1": "GND", "2": "PERMIT0_CPU", "3": "PERMIT1_CPU",
                      "4": "PERMIT2_CPU", "5": "PERMIT3_CPU"}),
    ("C8", "C", "100n", FP["C"], 292, 40, False, {"1": "+3V3", "2": "GND"}),
    ("C9", "C", "100n", FP["C"], 292, 90, False, {"1": "+3V3", "2": "GND"}),

    # spare-GPIO expansion header: every unused DevKitC GPIO plus a ground.
    # Leave straps (GPIO0/3/45/46) undriven at boot; GPIO35-37 are unusable
    # on octal-PSRAM (R8) modules; GPIO19/20 are USB D-/D+; GPIO43/44 are
    # the console UART.
    ("J2", "Conn_2x07", "EXPANSION: spare GPIOs + GND (see README for pin cautions)",
     "Connector_PinHeader_2.54mm:PinHeader_2x07_P2.54mm_Vertical",
     240, 170, False, {"1": "GPIO0", "2": "GPIO3", "3": "GPIO45", "4": "GPIO46",
                       "5": "GPIO35", "6": "GPIO36", "7": "GPIO37", "8": "GPIO43",
                       "9": "GPIO44", "10": "GPIO19", "11": "GPIO20",
                       "12": "GPIO38", "13": "GPIO48", "14": "GND"}),
]

FLAG_STATIONS = {"VBAT": (220, 40), "GND": (235, 40)}

TEXTS = [
    ("BATTERY PWR + BALANCE-CONNECTOR SENSE (VBAT = 4S, 12.0-16.8V)", 30, 28),
    ("PER-PACK DIVIDERS + ADC PROTECTION (calibrate at install)", 30, 68),
    ("PULL-UPS (remove I2C pull-ups from ALL INA226 modules)", 115, 68),
    ("ZYNQ / HB / UART SERIES", 115, 94),
    ("BATTERY CURRENT IS DEDUCED FROM THE FOUR MOTOR INA226s", 30, 120),
    ("ESP32-S3-DevKitC-1 (spare GPIOs on J2)", 60, 132),
    ("MON HARNESS 0-3 (STOP chain: J9 -> MON0 -> ... -> MON3 -> sense)", 150, 120),
    ("OPERATOR CONTROLS", 30, 176),
    ("WATCHDOG + HALT PERMIT GATE (inhibit-only)", 225, 28),
    ("SPARE-GPIO EXPANSION (straps/PSRAM/USB/console: see README)", 215, 150),
]


def grid(v):
    return round(round(v / 1.27) * 1.27, 2)


def pin_world(X, Y, px, py):
    return (round(X + px, 2), round(Y - py, 2))


def away(ang):
    return {0: (-1, 0), 180: (1, 0), 90: (0, 1), 270: (0, -1)}[ang]


def main():
    body = []
    labels = []
    wires = []
    ncs = []
    powers = []
    intent = {}
    pwr_i = [0]

    def wire(a, b):
        wires.append('(wire (pts (xy %.2f %.2f) (xy %.2f %.2f)) (stroke (width 0) (type default)) (uuid "%s"))'
                     % (a[0], a[1], b[0], b[1], u()))

    def place_power(net, at, ang=0):
        pwr_i[0] += 1
        ref = "#PWR%03d" % pwr_i[0] if net != "PWR_FLAG" else "#FLG%03d" % pwr_i[0]
        vy = at[1] + 2.2 if net == "GND" else at[1] - 3.2
        powers.append(
            '(symbol (lib_id "MonitorBoard:%s") (at %.2f %.2f %d) (unit 1) (in_bom no) (on_board no) (dnp no) (uuid "%s")'
            ' (property "Reference" "%s" (at %.2f %.2f 0) (effects (font (size 1 1)) hide))'
            ' (property "Value" "%s" (at %.2f %.2f 0) (effects (font (size .85 .85))))'
            ' (property "Footprint" "" (at 0 0 0) (effects (font (size 1 1)) hide))'
            ' (instances (project "%s" (path "/%s" (reference "%s") (unit 1)))))'
            % (net, at[0], at[1], ang, u(), ref, at[0], at[1], net,
               at[0], vy, PROJECT, ROOT_UUID, ref))

    def label(net, at, dirv):
        if dirv == (1, 0):
            ang, just = 0, "left"
        elif dirv == (-1, 0):
            ang, just = 180, "right"
        elif dirv == (0, -1):
            ang, just = 90, "left"
        else:
            ang, just = 270, "left"
        labels.append('(label "%s" (at %.2f %.2f %d) (effects (font (size 1.27 1.27)) (justify %s)) (uuid "%s"))'
                      % (net, at[0], at[1], ang, just, u()))

    for ref, symname, value, fp, X, Y, dnp, conn in COMPONENTS:
        X, Y = grid(X), grid(Y)
        d = SYMS[symname]
        if symname in ("R", "C", "CP", "D"):
            rx, ry, vx, vy = X + 1.6, Y - 1.8, X + 1.6, Y + 0.8
            just = ' (justify left)'
        else:
            rx, ry, vx, vy = X, Y - d["h"] - 6.5, X, Y - d["h"] - 4.2
            just = ''
        body.append(
            '(symbol (lib_id "MonitorBoard:%s") (at %.2f %.2f 0) (unit 1) (in_bom yes) (on_board yes) (dnp %s) (uuid "%s")'
            ' (property "Reference" "%s" (at %.2f %.2f 0) (effects (font (size 1.3 1.3))%s))'
            ' (property "Value" "%s" (at %.2f %.2f 0) (effects (font (size 1 1))%s))'
            ' (property "Footprint" "%s" (at %.2f %.2f 0) (effects (font (size 1 1)) hide))'
            ' (instances (project "%s" (path "/%s" (reference "%s") (unit 1)))))'
            % (symname, X, Y, "yes" if dnp else "no", u(),
               ref, rx, ry, just, value, vx, vy, just, fp, X, Y,
               PROJECT, ROOT_UUID, ref))
        intent[ref] = {}
        for num, _nm, px, py, ang, _et in d["pins"]:
            net = conn.get(num)
            if net is None:
                raise SystemExit("unmapped pin %s.%s" % (ref, num))
            P = pin_world(X, Y, px, py)
            dv = away(ang)
            if isinstance(net, tuple):
                intent[ref][num] = None
                ncs.append('(no_connect (at %.2f %.2f) (uuid "%s"))' % (P[0], P[1], u()))
                continue
            intent[ref][num] = net
            E = (round(P[0] + dv[0] * STUB, 2), round(P[1] + dv[1] * STUB, 2))
            wire(P, E)
            if net in POWER_NETS:
                if dv == (1, 0):
                    place_power(net, E, 270)
                elif dv == (-1, 0):
                    place_power(net, E, 90)
                else:
                    place_power(net, E)
            else:
                label(net, E, dv)

    for net, at in FLAG_STATIONS.items():
        at = (grid(at[0]), grid(at[1]))
        place_power(net, at)
        place_power("PWR_FLAG", at)

    texts = "".join('(text "%s" (at %d %d 0) (effects (font (size 2 2)) (justify left)) (uuid "%s"))'
                    % (t, x, y, u()) for t, x, y in TEXTS)

    libsyms = "".join(sym_sexpr(n, d) for n, d in SYMS.items())
    with open(os.path.join(OUT_DIR, "MonitorBoard.kicad_sym"), "w") as f:
        f.write('(kicad_symbol_lib (version 20251024) (generator "gen_schematic")'
                ' %s)\n' % libsyms.replace('"MonitorBoard:', '"'))
    sch = ('(kicad_sch (version 20260306) (generator "eeschema") (generator_version "10.0")'
           ' (uuid "%s") (paper "A2")'
           ' (title_block (title "DMOTOR central monitor / protection module") (date "2026-12-06") (rev "B")'
           ' (comment 1 "ESP32-S3 owns fault detection, arming and HB to the Zynq; assert-only")'
           ' (comment 2 "See dmotor/DMOTOR_CONTROL.md and monitor/README.md"))'
           ' (lib_symbols %s) %s %s %s %s %s'
           ' (sheet_instances (path "/" (page "1")))'
           ')' % (ROOT_UUID, libsyms, "".join(wires), "".join(ncs),
                  "".join(labels), "".join(body) + "".join(powers), texts))

    with open(os.path.join(OUT_DIR, "monitor-board.kicad_sch"), "w") as f:
        f.write(sch + "\n")
    with open(os.path.join(OUT_DIR, "circuit-intent.json"), "w") as f:
        json.dump(intent, f, indent=1, sort_keys=True)
    print("wrote monitor-board.kicad_sch (%d components, %d power symbols)"
          % (len(COMPONENTS), pwr_i[0]))


if __name__ == "__main__":
    main()
