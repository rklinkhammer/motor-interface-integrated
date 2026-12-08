#!/usr/bin/env python3
"""Generate motor-board.kicad_sch (rev A) and circuit-intent.json.

Flat single-sheet schematic, all symbols embedded, connectivity through
local labels and power symbols, per the per-motor PCB brief in ../README.md
and dmotor/DMOTOR_CONTROL.md. Deterministic except for UUIDs.
"""
import json
import os
import uuid

OUT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT_UUID = "a7c0a9f2-5f05-4bd0-9b1b-2f6d1a3e8c01"
PROJECT = "motor-board"
POWER_NETS = {"GND", "+5V", "+3V3", "BUS12", "FPGA_3V3"}
STUB = 3.81
BEND = 2.54


def u():
    return str(uuid.uuid4())


# ---------------------------------------------------------------- symbols
# pins: (number, name, x, y, angle, etype)  -- symbol coords, y up,
# (x, y) is the connection point, pin extends `length` toward the body.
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


LIBW = {}
LIBH = {}
CUR = None


def sym(name, w, h):
    global CUR
    LIBW[name] = w
    LIBH[name] = h
    CUR = name


SYMS = {}

sym("DRV8263H_5238", 15.24, 21.59)
SYMS["DRV8263H_5238"] = dict(
    ref="U", w=15.24, h=21.59,
    pins=box_pins(
        left=[("VIN", "VIN", 19.05, "power_in"), ("GND", "GND", 16.51, "passive"),
              ("VDD", "VDD", 8.89, "power_in"), ("SLEEP", "SLEEP", 6.35, "passive"),
              ("DRVOFF", "DRVOFF", 3.81, "passive"), ("EN", "EN", 1.27, "passive"),
              ("PH", "PH", -1.27, "passive"), ("MODE", "MODE", -3.81, "passive"),
              ("SR", "SR", -6.35, "passive"), ("DIAG", "DIAG", -8.89, "passive"),
              ("ITRIP", "ITRIP", -11.43, "passive"), ("IPROPI", "IPROPI", -13.97, "passive"),
              ("FAULT", "FAULT", -16.51, "open_collector"), ("VM", "VM", -19.05, "passive")],
        right=[("OUT1", "OUT1", 16.51, "passive"), ("OUT2", "OUT2", 13.97, "passive")]))

sym("VREG78", 10.16, 5.08)
SYMS["VREG78"] = dict(
    ref="U", w=10.16, h=5.08,
    pins=box_pins(left=[("1", "IN", 1.27, "power_in")],
                  right=[("3", "OUT", 1.27, "power_out")],
                  bottom=[("2", "GND", 0.0, "passive")]))

sym("INA226_HiLetgo", 10.16, 11.43)
SYMS["INA226_HiLetgo"] = dict(
    ref="U", w=10.16, h=11.43,
    pins=box_pins(
        left=[("1", "VCC", 8.89, "power_in"), ("2", "GND", 6.35, "passive"),
              ("3", "SDA", 3.81, "bidirectional"), ("4", "SCL", 1.27, "input"),
              ("5", "ALE", -1.27, "open_collector"), ("6", "VBUS", -3.81, "passive"),
              ("7", "IN-", -6.35, "passive"), ("8", "IN+", -8.89, "passive")],
        right=[]))

sym("CD4050B", 10.16, 10.16)
SYMS["CD4050B"] = dict(
    ref="U", w=10.16, h=10.16,
    pins=box_pins(
        left=[("3", "1A", 6.35, "input"), ("5", "2A", 3.81, "input"),
              ("7", "3A", 1.27, "input"), ("9", "4A", -1.27, "input"),
              ("11", "5A", -3.81, "input"), ("14", "6A", -6.35, "input")],
        right=[("2", "1Y", 6.35, "output"), ("4", "2Y", 3.81, "output"),
               ("6", "3Y", 1.27, "output"), ("10", "4Y", -1.27, "output"),
               ("12", "5Y", -3.81, "output"), ("15", "6Y", -6.35, "output")],
        top=[("1", "VDD", 0.0, "power_in")],
        bottom=[("8", "VSS", -2.54, "power_in"), ("13", "NC", 2.54, "no_connect"),
                ("16", "NC", 5.08, "no_connect")]))

for n in (2, 3, 4, 6, 10):
    sym("Conn_1x%02d" % n, 5.08, max((n * 2.54) / 2, 2.54))
    SYMS["Conn_1x%02d" % n] = dict(
        ref="J", w=5.08, h=max((n * 2.54) / 2, 2.54),
        pins=box_pins(left=[(str(i + 1), str(i + 1), ((n - 1) * 1.27) - i * 2.54, "passive")
                            for i in range(n)], right=[]))

sym("Conn_2x04", 5.08, 5.08)
SYMS["Conn_2x04"] = dict(
    ref="J", w=5.08, h=5.08,
    pins=box_pins(
        left=[(str(2 * i + 1), str(2 * i + 1), 3.81 - i * 2.54, "passive")
              for i in range(4)],
        right=[(str(2 * i + 2), str(2 * i + 2), 3.81 - i * 2.54, "passive")
               for i in range(4)]))

for nm in ("R", "C", "CP"):
    SYMS[nm] = dict(ref=nm[0], w=1.016 if nm == "R" else 1.27, h=2.54,
                    pins=[("1", "~", 0.0, 3.81, 270, "passive"),
                          ("2", "~", 0.0, -3.81, 90, "passive")])

SYMS["2N3904"] = dict(ref="Q", w=2.54, h=5.08,
                      pins=[("2", "B", -5.08, 0.0, 0, "input"),
                            ("1", "E", 2.54, -5.08, 90, "passive"),
                            ("3", "C", 2.54, 5.08, 270, "passive")])

SYMS["D"] = dict(ref="D", w=1.27, h=2.54,
                 pins=[("1", "K", 0.0, 3.81, 270, "passive"),
                       ("2", "A", 0.0, -3.81, 90, "passive")])

# 3-terminal trimmer (1 = top, 2 = wiper out the right side, 3 = bottom)
SYMS["RV"] = dict(ref="RV", w=1.016, h=2.54,
                  pins=[("1", "1", 0.0, 3.81, 270, "passive"),
                        ("2", "2", 3.81, 0.0, 180, "passive"),
                        ("3", "3", 0.0, -3.81, 90, "passive")])

# single-pin test point (wire loop)
SYMS["TP"] = dict(ref="TP", w=1.27, h=1.27,
                  pins=[("1", "1", 0.0, -2.54, 90, "passive")])

# 4-terminal Kelvin shunt (1/4 = current path, 2/3 = sense taps on the right)
SYMS["SHUNT4"] = dict(ref="R", w=1.27, h=3.81,
                      pins=[("1", "1", 0.0, 6.35, 270, "passive"),
                            ("4", "4", 0.0, -6.35, 90, "passive"),
                            ("2", "2", 3.81, 2.54, 180, "passive"),
                            ("3", "3", 3.81, -2.54, 180, "passive")])

for pw in POWER_NETS:
    SYMS[pw] = dict(ref="#PWR", power=True, w=0, h=0,
                    pins=[("1", pw, 0.0, 0.0, 90 if pw == "GND" else 270, "power_in")])
SYMS["PWR_FLAG"] = dict(ref="#FLG", power=True, w=0, h=0,
                        pins=[("1", "pwr", 0.0, 0.0, 270, "power_out")])


def sym_sexpr(name, d):
    ref = d["ref"]
    hide_ref = " (effects (font (size 1 1)) hide)" if d.get("power") else \
        " (effects (font (size 1.3 1.3)))"
    s = ['(symbol "MotorBoard:%s" (pin_numbers (hide yes)) (pin_names (offset 0.254))'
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


# ------------------------------------------------------------- components
# (ref, symbol, value, footprint, X, Y, dnp, {pin: net or ('NC',)})
FP = {
    "R": "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal",
    "C": "Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P5.00mm",
}
COMPONENTS = [
    ("J1", "Conn_1x02", "12V IN (regulated)", "Motor_Interface:Phoenix_1714971_MKDS5_2_9.52",
     40, 45, False, {"1": "VIN_RAW", "2": "GND"}),
    # Kelvin-sensed shunt in the 12 V feed: Ohmite 13FR005E, 2-terminal,
    # active (the 4-terminal 13FPR was discontinued June 2025; LVR03 is EOL).
    # The footprint mounts it at the datasheet measuring span M=33.3mm, so
    # pad-to-pad resistance equals the calibrated 5m 1%; pads 2/3 are
    # co-located net-tie sense taps feeding SNS_HI/SNS_LO to the INA226.
    ("R12", "SHUNT4", "5m 3W Ohmite 13FR005E",
     "Motor_Interface:Ohmite_13F_KelvinPads_P33.30mm",
     75, 45, False, {"1": "VIN_RAW", "2": "SNS_HI", "3": "SNS_LO", "4": "BUS12"}),
    # bulk upsized 2026-11-01 (review item: carrier has ~8.9uF onboard, bulk
    # position NP; Pololu recommends >= a few hundred uF). D10/P5 footprint
    # accepts 220-470uF for transient characterization (ISSUES.md I6).
    ("C1", "CP", "220u 25V", "Capacitor_THT:CP_Radial_D10.0mm_P5.00mm",
     95, 45, False, {"1": "BUS12", "2": "GND"}),
    # optional TVS across BUS12, fitted per transient characterization (also
    # covers regen pump-up if the vehicle 12 V regulator cannot sink)
    ("D1", "D", "DNP: P6KE16A TVS (char.)",
     "Diode_THT:D_DO-15_P10.16mm_Horizontal",
     125, 45, False, {"1": "BUS12", "2": "GND"}),
    ("C2", "C", "100n", FP["C"], 110, 45, False, {"1": "BUS12", "2": "GND"}),
    # L7805CV linear (replaced the Pololu D24V5F5 module 2026-10-31 on
    # cost): 12 V -> 5 V at the encoder-only load (<=100 mA gate, ISSUES.md
    # I6) dissipates <=0.7 W free-standing TO-220, no heatsink, no EMI
    ("U2", "VREG78", "L7805CV", "Package_TO_SOT_THT:TO-220-3_Vertical",
     155, 47, False, {"1": "BUS12", "2": "GND", "3": "+5V"}),
    ("C8", "C", "330n", FP["C"], 140, 45, False, {"1": "BUS12", "2": "GND"}),  # L7805 input bypass per ST app guidance
    ("C7", "CP", "10u 25V", "Capacitor_THT:CP_Radial_D5.0mm_P2.00mm",
     185, 45, False, {"1": "+5V", "2": "GND"}),
    ("C3", "C", "100n", FP["C"], 200, 45, False, {"1": "+3V3", "2": "GND"}),

    # HiLetgo INA226 module on a 1x8 header, pin order per
    # https://how2electronics.com/how-to-use-ina226-dc-current-sensor-with-arduino/
    # (1 VCC, 2 GND, 3 SDA, 4 SCL, 5 ALE, 6 VBUS, 7 IN-, 8 IN+).
    # Onboard 0.1R shunt REMOVED; IN+/IN- are Kelvin pad taps at the
    # 13FR005E's pads (SNS_HI/SNS_LO); VBUS reads the bus at the sense-low
    # node (negligible VBUS bias current -> no IR error).
    # Address set on the module's A0/A1 pads; I2C pull-ups on one module only.
    ("U3", "INA226_HiLetgo", "HiLetgo INA226 module (shunt removed)",
     "Connector_PinHeader_2.54mm:PinHeader_1x08_P2.54mm_Vertical",
     70, 115, False, {"1": "+3V3", "2": "GND", "3": "SDA", "4": "SCL",
                      "5": "ALERT", "6": "SNS_LO", "7": "SNS_LO", "8": "SNS_HI"}),
    ("C4", "C", "100n", FP["C"], 110, 112, False, {"1": "+3V3", "2": "GND"}),

    ("U1", "DRV8263H_5238", "Pololu 5238", "Pololu_Carriers:Pololu_DRV8263H_5238_HeaderRows",
     # VDD/SLEEP on +3V3: the carrier's onboard nFAULT pull-up then sits at
     # 3.3 V (ESP32-safe, ISSUES.md I1), and losing the MON harness puts the
     # driver to sleep (coast)
     70, 195, False, {"VIN": "BUS12", "GND": "GND", "VDD": "+3V3", "SLEEP": "+3V3",
                      "DRVOFF": "DRVOFF", "EN": "PWM_DRV", "PH": "DIR_DRV", "MODE": "GND",
                      "SR": "GND", "DIAG": "DIAG_SET", "ITRIP": "ITRIP", "IPROPI": "IPROPI",
                      "FAULT": "NFAULT", "VM": ("NC",), "OUT1": "OUT1", "OUT2": "OUT2"}),
    ("R1", "R", "1k", FP["R"], 125, 180, False, {"1": "PWM", "2": "PWM_DRV"}),
    ("R2", "R", "100k", FP["R"], 140, 180, False, {"1": "PWM_DRV", "2": "GND"}),
    ("R3", "R", "1k", FP["R"], 155, 180, False, {"1": "DIR", "2": "DIR_DRV"}),
    ("R4", "R", "100k", FP["R"], 170, 180, False, {"1": "DIR_DRV", "2": "GND"}),
    ("R5", "R", "9.1k 1%", FP["R"], 185, 180, False, {"1": "DIAG_SET", "2": "GND"}),
    ("R6", "R", "10k", FP["R"], 200, 180, False, {"1": "+5V", "2": "DRVOFF"}),
    ("R10", "R", "100k 1%", FP["R"], 125, 210, False, {"1": "IPROPI", "2": "IPROPI_F"}),
    ("R11", "R", "100k 1%", FP["R"], 140, 210, False, {"1": "IPROPI_F", "2": "GND"}),
    ("C6", "C", "10n", FP["C"], 155, 210, False, {"1": "IPROPI_F", "2": "GND"}),
    ("R9", "R", "10k", FP["R"], 170, 210, False, {"1": "+3V3", "2": "NFAULT"}),
    # ITRIP current-regulation level select (DRV8263H 5-level pin, senses
    # resistance to GND): RV1 25-turn rheostat (wiper tied to the low end;
    # wiper failure -> max resistance -> carrier default, not disable) in
    # series with floor resistor R13 so the trimmer can never reach the
    # disable band (ITRIP hard to GND DISABLES current regulation - Pololu
    # #5238 docs). Shipped: RV1 fitted, R13 DNP -> chain open -> carrier
    # default 3 V trip (~10 A @ 300 mV/A). D03b calibration: fit R13 (floor
    # value or wire link per the full-datasheet level table), then trim RV1
    # into the ~3 A band while measuring resistance/voltage at TP1 -> TP2.
    ("RV1", "RV", "100k 25-turn 3296W",
     "Potentiometer_THT:Potentiometer_Bourns_3296W_Vertical",
     185, 210, False, {"1": "ITRIP", "2": "ITRIP_SET", "3": "ITRIP_SET"}),
    # floor value specified 2026-11-01: 6.8k 1% guarantees never-disable
    # (disable band is ~GND-tied, <=10-20R) and 6.8k + RV1 0-100k reaches
    # the lowest useful ITRIP level under both candidate level ladders
    # (8.2k family nominal or 16k Pololu-scaled). Still fitted at D03b, not
    # at build: with the trimmer at an arbitrary position a populated chain
    # would select a random level.
    ("R13", "R", "DNP: 6.8k 1% at D03b", FP["R"], 200, 210, False,
     {"1": "ITRIP_SET", "2": "GND"}),
    ("TP1", "TP", "ITRIP", "TestPoint:TestPoint_Loop_D2.50mm_Drill1.0mm",
     215, 210, False, {"1": "ITRIP"}),
    ("TP2", "TP", "GND", "TestPoint:TestPoint_Loop_D2.50mm_Drill1.0mm",
     228, 210, False, {"1": "GND"}),

    ("Q1", "2N3904", "2N3904", "Package_TO_SOT_THT:TO-92_Inline",
     235, 195, False, {"2": "Q1_B", "1": "STOP_CHAIN", "3": "DRVOFF"}),
    ("R7", "R", "4.7k", FP["R"], 255, 190, False, {"1": "PERMIT", "2": "Q1_B"}),
    ("R8", "R", "100k", FP["R"], 270, 190, False, {"1": "Q1_B", "2": "STOP_CHAIN"}),

    ("U4", "CD4050B", "CD4050BE", "Package_DIP:DIP-16_W7.62mm",
     80, 262, False, {"1": "FPGA_3V3", "8": "GND", "3": "QA_5", "2": "QA_3V3",
                      "5": "QB_5", "4": "QB_3V3",
                      "7": "SP1_IN", "9": "SP2_IN", "11": "SP3_IN", "14": "SP4_IN",
                      "6": "SP1_OUT", "10": "SP2_OUT", "12": "SP3_OUT",
                      "15": "SP4_OUT", "13": ("NCPIN",), "16": ("NCPIN",)}),
    ("C5", "C", "100n", FP["C"], 115, 258, False, {"1": "FPGA_3V3", "2": "GND"}),
    ("J2", "Conn_1x06", "MOTOR: M+ M- 5V GND QA QB",
     "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-6-5.08_1x06_P5.08mm_Horizontal",
     165, 260, False, {"1": "OUT1", "2": "OUT2", "3": "+5V", "4": "GND",
                       "5": "QA_5", "6": "QB_5"}),
    ("J3", "Conn_1x06", "FPGA: 3V3 PWM DIR QA QB GND",
     "Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical",
     210, 260, False, {"1": "FPGA_3V3", "2": "PWM", "3": "DIR", "4": "QA_3V3",
                       "5": "QB_3V3", "6": "GND"}),
    ("J4", "Conn_1x10", "MON: 3V3 GND SDA SCL ALERT nFAULT PERMIT IPROPI STOP STOP",
     "Connector_PinHeader_2.54mm:PinHeader_1x10_P2.54mm_Vertical",
     265, 120, False, {"1": "+3V3", "2": "GND", "3": "SDA", "4": "SCL", "5": "ALERT",
                       "6": "NFAULT", "7": "PERMIT", "8": "IPROPI_F",
                       "9": "STOP_CHAIN", "10": "STOP_CHAIN"}),

    # Spare CD4050 channels: one 2x4 header (odd pins = spare inputs, even
    # pins = GND; shunt each unused column so CMOS inputs never float) and one
    # 1x4 header for the spare outputs.
    ("JP1", "Conn_2x04", "SPARE IN 1-4 / GND (shunt each unused column)",
     "Connector_PinHeader_2.54mm:PinHeader_2x04_P2.54mm_Vertical",
     260, 255, False, {"1": "SP1_IN", "2": "GND", "3": "SP2_IN", "4": "GND",
                       "5": "SP3_IN", "6": "GND", "7": "SP4_IN", "8": "GND"}),
    ("JP2", "Conn_1x04", "SPARE OUT 1-4",
     "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical",
     295, 255, False, {"1": "SP1_OUT", "2": "SP2_OUT", "3": "SP3_OUT",
                       "4": "SP4_OUT"}),
]

FLAG_STATIONS = {"BUS12": (320, 40), "+3V3": (335, 40), "FPGA_3V3": (355, 40),
                 "GND": (375, 40)}

TEXTS = [
    ("POWER ENTRY / SHUNT / 5V", 30, 28),
    ("CURRENT MONITOR: HiLetgo INA226 module, 1x8 header (remove onboard 0.1R shunt; IN+/IN- sense R12; set A0/A1 pads per board)", 30, 98),
    ("DRIVER / IPROPI / PERMIT (DRVOFF pull-up = coast default; Q1 return via STOP chain)", 30, 164),
    ("ENCODER LEVEL SHIFT / MOTOR / FPGA", 30, 242),
    ("SPARE BUFFER CHANNELS (JP1: shunt unused input columns to GND)", 245, 242),
    ("MONITOR HARNESS", 250, 100),
    ("POWER FLAGS", 315, 28),
]


def grid(v):
    return round(round(v / 1.27) * 1.27, 2)


def pin_world(X, Y, px, py):
    return (round(X + px, 2), round(Y - py, 2))


def away(ang):
    # direction pointing away from the body, world coords (y down)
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
            '(symbol (lib_id "MotorBoard:%s") (at %.2f %.2f %d) (unit 1) (in_bom no) (on_board no) (dnp no) (uuid "%s")'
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
        labels.append('(global_label "%s" (shape passive) (at %.2f %.2f %d) (effects (font (size 1.27 1.27)) (justify %s)) (uuid "%s"))'
                      % (net, at[0], at[1], ang, just, u()))

    for ref, symname, value, fp, X, Y, dnp, conn in COMPONENTS:
        X, Y = grid(X), grid(Y)
        d = SYMS[symname]
        if symname in ("R", "C", "CP"):
            rx, ry, vx, vy, rot = X + 1.6, Y - 1.8, X + 1.6, Y + 0.8, 0
            just = ' (justify left)'
        elif symname == "2N3904":
            rx, ry, vx, vy, rot = X - 4.5, Y - 7.5, X - 4.5, Y - 5.2, 0
            just = ' (justify left)'
        else:
            rx, ry, vx, vy, rot = X, Y - d["h"] - 6.5, X, Y - d["h"] - 4.2, 0
            just = ''
        body.append(
            '(symbol (lib_id "MotorBoard:%s") (at %.2f %.2f 0) (unit 1) (in_bom yes) (on_board %s) (dnp %s) (uuid "%s")'
            ' (property "Reference" "%s" (at %.2f %.2f %d) (effects (font (size 1.3 1.3))%s))'
            ' (property "Value" "%s" (at %.2f %.2f %d) (effects (font (size 1 1))%s))'
            ' (property "Footprint" "%s" (at %.2f %.2f 0) (effects (font (size 1 1)) hide))'
            ' (instances (project "%s" (path "/%s" (reference "%s") (unit 1)))))'
            % (symname, X, Y, "no" if ref=="C9" else "yes", "yes" if dnp else "no", u(),
               ref, rx, ry, rot, just, value, vx, vy, rot, just, fp, X, Y,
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
                if net[0] == "NC":
                    ncs.append('(no_connect (at %.2f %.2f) (uuid "%s"))' % (P[0], P[1], u()))
                continue
            intent[ref][num] = net
            E = (round(P[0] + dv[0] * STUB, 2), round(P[1] + dv[1] * STUB, 2))
            wire(P, E)
            if net in POWER_NETS and dv not in ((1, 0), (-1, 0)):
                if dv == (1, 0):
                    place_power(net, E, 270)
                elif dv == (-1, 0):
                    place_power(net, E, 90)
                else:
                    place_power(net, E)
            else:
                if dv[0] == 0:
                    elbow=(E[0]+5.08,E[1])
                    wire(E,elbow)
                    label(net,elbow,(1,0))
                else:
                    label(net, E, dv)

    for net, at in FLAG_STATIONS.items():
        at = (grid(at[0]), grid(at[1]))
        place_power(net, at)
        flag_at=(at[0]+10.16,at[1])
        wire(at,flag_at)
        place_power("PWR_FLAG", flag_at)

    texts = "".join('(text "%s" (at %d %d 0) (effects (font (size 2 2)) (justify left)) (uuid "%s"))'
                    % (t, x, y, u()) for t, x, y in TEXTS)

    libsyms = "".join(sym_sexpr(n, d) for n, d in SYMS.items())
    with open(os.path.join(OUT_DIR, "MotorBoard.kicad_sym"), "w") as f:
        f.write('(kicad_symbol_lib (version 20251024) (generator "gen_schematic")'
                ' %s)\n'
                % libsyms.replace('"MotorBoard:', '"'))
    sch = ('(kicad_sch (version 20260306) (generator "eeschema") (generator_version "10.0")'
           ' (uuid "%s") (paper "A2")'
           ' (title_block (title "DMOTOR per-motor driver board") (date "2026-12-06") (rev "D REVIEW")'
           ' (comment 1 "One DRV8263H carrier per board; protection policy in central monitor")'
           ' (comment 2 "See dmotor/DMOTOR_CONTROL.md and motor-board/README.md"))'
           ' (lib_symbols %s) %s %s %s %s %s'
           ' (sheet_instances (path "/" (page "1")))'
           ')' % (ROOT_UUID, libsyms, "".join(wires), "".join(ncs),
                  "".join(labels), "".join(body) + "".join(powers), texts))

    with open(os.path.join(OUT_DIR, "motor-board.kicad_sch"), "w") as f:
        f.write(sch + "\n")
    with open(os.path.join(OUT_DIR, "circuit-intent.json"), "w") as f:
        json.dump(intent, f, indent=1, sort_keys=True)
    print("wrote motor-board.kicad_sch (%d components, %d power symbols)"
          % (len(COMPONENTS), pwr_i[0]))


if __name__ == "__main__":
    raise SystemExit("Use tools/gen_schematic.py for rev B")
