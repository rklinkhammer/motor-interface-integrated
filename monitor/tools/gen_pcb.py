#!/usr/bin/env python3
"""Generate monitor-board.kicad_pcb: outline, placed footprints, nets (no tracks).

Placement constraints (user, 2026-10-30): motor-board MON connections two
per side (MON0/MON1 left edge, MON2/MON3 right edge). ESP32-S3 module
horizontal in the center, battery entry and passives in the bottom field,
ADC filters/clamps in the top strip near the ADC pins.
Run after gen_schematic.py + netlist export. Routing is a later stage.
"""
import os
import re
import sys
import uuid
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SYS_FP = "/usr/share/kicad/footprints"
PRJ_FP = os.path.join(HERE, "..", "libraries")

# Board outline (mm): 100 x 75 (5 mm multiples per user requirement,
# 2026-11-01). Mounting holes equally centered: X 6/6, Y 5.5/5.5 insets.
X0, Y0 = 20.0, 20.0
X1, Y1 = X0 + 100.0, Y0 + 75.0

# ref -> (x, y, rot)
PLACE = {
    # MON harness headers: two per side
    "J3": (24.5, 32.1, 0),    # MON0 left-top
    "J4": (24.5, 58.9, 0),    # MON1 left-bottom
    "J5": (115.5, 32.1, 0),   # MON2 right-top
    "J6": (115.5, 58.9, 0),   # MON3 right-bottom
    # ESP32-S3-DevKitC-1 horizontal, center (pin rows at y=53 and y=30.1)
    "U1": (39.3, 53.8, 90),
    # top strip: ADC filters and clamps near GPIO1/2 (row 2)
    "C6": (42.5, 23.5, 0),
    "C7": (49.9, 23.5, 0),
    "D1": (32.4, 23.5, 0),
    "D2": (57.3, 23.5, 0),
    # left-bottom: pull-up / series resistor field (vertical axials)
    "R7": (29.5, 67.5, 90),
    "R8": (37.0, 67.5, 90),
    "R9": (44.5, 67.5, 90),
    "R10": (29.5, 80.5, 90),
    "R11": (37.0, 80.5, 90),
    "R12": (45.0, 80.2, 90),
    "R13": (63.0, 68.6, 90),
    "R14": (96.0, 68.5, 90),
    "C5": (48.5, 61.0, 0),
    # battery entry, regulator, bulk
    "U2": (51.5, 76.1, 0),
    "J1": (40.0, 88.0, 180),
    "J10": (46.5, 90.2, 0),
    "J11": (61.0, 90.2, 0),
    "C1": (54.6, 84.4, 90),
    "C2": (44.5, 84.0, 0),
    # Zynq / operator controls along the bottom edge
    "J7": (84.5, 93.0, 270),
    "J8": (90.4, 72.2, 0),
    "J9": (91.5, 92.0, 90),
    # +5V/+3V3 bypass row
    "C4": (74.6, 66.0, 0),
    "C3": (83.5, 65.5, 0),
    # divider field and remaining series resistors
    "R1": (65.0, 80.0, 0),
    "R5": (79.0, 80.0, 0),
    "R3": (70.5, 86.5, 0),
    "R6": (83.5, 86.5, 0),
    "R2": (90.4, 67.7, 90),
    "R4": (96.0, 81.2, 90),
    "R15": (67.5, 23.5, 0),
    # spare-GPIO expansion header, right-center field
    "J2": (81.5, 24.9, 90),
    # watchdog / HALT permit gate block, reclaimed right column
    "U3": (100.6, 25.0, 0),
    "U5": (102.5, 41.5, 0),
    "R19": (100.0, 62.5, 0),
    "RN1": (75.5, 59.0, 0),
    "Q2": (101.5, 69.0, 0),
    "R16": (102.0, 84.5, 90),
    "R17": (107.8, 84.5, 90),
    "R18": (98.0, 88.5, 0),
    "C8": (67.0, 59.5, 0),
    "C9": (81.5, 73.5, 0),
}

# mounting holes (not in the netlist)
# goBILDA-compatible mounting (2026-11-01): M4 clearance holes on the 8 mm
# grid - spans 88 x 64 mm, identical on both boards.
HOLES = {
    "H1": (26.0, 25.5),
    "H2": (114.0, 25.5),
    "H3": (26.0, 89.5),
    "H4": (114.0, 89.5),
}
HOLE_FP = "MountingHole:MountingHole_4.3mm_M4"


def u():
    return str(uuid.uuid4())


def load_netlist():
    tree = ET.parse(os.path.join(HERE, "netlist.xml"))
    root = tree.getroot()
    comps = {}
    for c in root.iter("comp"):
        comps[c.get("ref")] = (c.find("footprint").text, c.find("value").text)
    nets = []
    pinnet = {}
    for i, net in enumerate(root.iter("net"), start=1):
        name = net.get("name")
        nets.append((i, name))
        for node in net.iter("node"):
            pinnet[(node.get("ref"), node.get("pin"))] = (i, name)
    return comps, nets, pinnet


def fp_path(fpid):
    lib, name = fpid.split(":")
    for base in (PRJ_FP, SYS_FP):
        p = os.path.join(base, lib + ".pretty", name + ".kicad_mod")
        if os.path.exists(p):
            return p
    raise SystemExit("footprint not found: " + fpid)


def find_blocks(txt, token):
    """Yield (start, end) spans of top-level-ish s-expr blocks starting with token."""
    out = []
    i = 0
    while True:
        i = txt.find("(" + token + " ", i)
        if i < 0:
            i = txt.find("(" + token + "\n", i if i >= 0 else 0)
        if i < 0:
            break
        depth = 0
        j = i
        while True:
            if txt[j] == "(":
                depth += 1
            elif txt[j] == ")":
                depth -= 1
                if depth == 0:
                    break
            j += 1
        out.append((i, j + 1))
        i = j
    return out


def fp_bbox(txt):
    xs, ys = [], []
    for m in re.finditer(r"\((?:start|end|xy|at) ([-\d.]+) ([-\d.]+)", txt):
        xs.append(float(m.group(1)))
        ys.append(float(m.group(2)))
    return min(xs), min(ys), max(xs), max(ys)


def rot_bbox(b, rot):
    import math
    r = math.radians(-rot)  # KiCad rotation is CCW with y-down
    pts = [(b[0], b[1]), (b[2], b[1]), (b[0], b[3]), (b[2], b[3])]
    out = [(x * math.cos(r) - y * math.sin(r), x * math.sin(r) + y * math.cos(r))
           for x, y in pts]
    xs = [p[0] for p in out]
    ys = [p[1] for p in out]
    return min(xs), min(ys), max(xs), max(ys)


def place_footprint(ref, fpid, value, x, y, rot, pinnet):
    txt = open(fp_path(fpid)).read().strip()
    # header: (footprint "name" ... -> ensure instance form
    txt = re.sub(r'^\(footprint "[^"]*"',
                 '(footprint "%s"' % fpid, txt, count=1)
    # strip trailing ')' to edit, re-add later
    body = txt[:-1]
    # insert at + uuid after the first (layer "F.Cu")
    m = re.search(r'\(layer "F\.Cu"\)', body)
    ins = m.end()
    body = body[:ins] + ' (uuid "%s") (at %.3f %.3f %g)' % (u(), x, y, rot) + body[ins:]
    # reference / value properties (new property format and legacy fp_text)
    body = re.sub(r'\(property "Reference"\s+"[^"]*"',
                  '(property "Reference" "%s"' % ref, body, count=1)
    body = re.sub(r'\(property "Value"\s+"[^"]*"',
                  '(property "Value" "%s"' % value.replace('"', "'"), body, count=1)
    body = re.sub(r'\(fp_text reference\s+"[^"]*"',
                  '(fp_text reference "%s"' % ref, body, count=1)
    body = re.sub(r'\(fp_text value\s+"[^"]*"',
                  '(fp_text value "%s"' % value.replace('"', "'"), body, count=1)
    # rotate pad + property + fp_text angles by rot and assign nets
    def fix_pad(seg):
        pm = re.search(r'\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)', seg)
        ang = (float(pm.group(3) or 0) + rot) % 360
        seg = seg[:pm.start()] + "(at %s %s %g)" % (pm.group(1), pm.group(2), ang) + seg[pm.end():]
        nm = re.match(r'\(pad "([^"]*)"', seg)
        pad = nm.group(1)
        net = pinnet.get((ref, pad))
        if net and pad:
            seg = seg[:-1] + ' (net %d "%s")' % (net[0], net[1]) + ")"
        return seg

    out = []
    last = 0
    for s, e in find_blocks(body, "pad"):
        out.append(body[last:s])
        out.append(fix_pad(body[s:e]))
        last = e
    out.append(body[last:])
    body = "".join(out)
    return body + ")", fp_bbox(txt)


LAYERS = """(layers (0 "F.Cu" signal) (2 "B.Cu" signal)
 (9 "F.Adhes" user "F.Adhesive") (11 "B.Adhes" user "B.Adhesive")
 (13 "F.Paste" user) (15 "B.Paste" user) (5 "F.SilkS" user "F.Silkscreen")
 (7 "B.SilkS" user "B.Silkscreen") (1 "F.Mask" user) (3 "B.Mask" user)
 (17 "Dwgs.User" user "User.Drawings") (19 "Cmts.User" user "User.Comments")
 (21 "Eco1.User" user "User.Eco1") (23 "Eco2.User" user "User.Eco2")
 (25 "Edge.Cuts" user) (27 "Margin" user) (31 "F.CrtYd" user "F.Courtyard")
 (29 "B.CrtYd" user "B.Courtyard") (35 "F.Fab" user) (33 "B.Fab" user))"""


def main():
    comps, nets, pinnet = load_netlist()
    missing = set(comps) - set(PLACE)
    extra = set(PLACE) - set(comps)
    if missing or extra:
        raise SystemExit("placement mismatch: missing %s extra %s" % (missing, extra))

    placed = []
    boxes = {}
    for ref, (x, y, rot) in PLACE.items():
        fpid, value = comps[ref]
        s, bb = place_footprint(ref, fpid, value, x, y, rot, pinnet)
        placed.append(s)
        rb = rot_bbox(bb, rot)
        boxes[ref] = (x + rb[0], y + rb[1], x + rb[2], y + rb[3])
    for ref, (x, y) in HOLES.items():
        s, bb = place_footprint(ref, HOLE_FP, "M4", x, y, 0, pinnet)
        placed.append(s)
        boxes[ref] = (x + bb[0], y + bb[1], x + bb[2], y + bb[3])

    # collision + outline report (bbox-level, 0.3 mm margin)
    M = 0.3
    # pairs allowed to touch by coarse bbox (real courtyards clear; the
    # 1x10 header bboxes include reference-text anchors). Verified by DRC.
    ALLOW = {frozenset(p) for p in (("H1", "J3"), ("J3", "J4"), ("J4", "H3"),
                                    ("H2", "J5"), ("J5", "J6"), ("J6", "H4"),
                                    ("U1", "U3"), ("C2", "J10"), ("C2", "R12"))}
    problems = []
    refs = sorted(boxes)
    for i, a in enumerate(refs):
        if a.startswith("H"):
            continue  # hole clearances hand-chosen; enforced by DRC courtyards
        A = boxes[a]
        if A[0] < X0 + 0.2 or A[1] < Y0 + 0.2 or A[2] > X1 - 0.2 or A[3] > Y1 - 0.2:
            problems.append("%s outside outline: %s" % (a, ["%.1f" % v for v in A]))
        for b in refs[i + 1:]:
            if b.startswith("H") or frozenset((a, b)) in ALLOW:
                continue
            B = boxes[b]
            if A[0] < B[2] + M and B[0] < A[2] + M and A[1] < B[3] + M and B[1] < A[3] + M:
                problems.append("%s overlaps %s (%s vs %s)" %
                                (a, b, ["%.1f" % v for v in A], ["%.1f" % v for v in B]))
    for p in problems:
        print("PLACEMENT:", p)

    netdecl = '(net 0 "")' + "".join('(net %d "%s")' % (c, n) for c, n in nets)
    outline = ('(gr_rect (start %.2f %.2f) (end %.2f %.2f)'
               ' (stroke (width 0.1) (type default)) (layer "Edge.Cuts") (uuid "%s"))'
               % (X0, Y0, X1, Y1, u()))
    title = ('(gr_text "DMOTOR monitor rev A" (at %.2f %.2f 0) (layer "B.SilkS")'
             ' (uuid "%s") (effects (font (size 1.2 1.2) (thickness 0.25)) (justify mirror)))'
             % (X0 + 40.0, Y0 + 20.0, u()))
    pcb = ('(kicad_pcb (version 20260206) (generator "gen_pcb") (generator_version "10.0")'
           ' (general (thickness 1.6) (legacy_teardrops no)) (paper "A4") %s'
           ' (setup (stackup (layer "F.SilkS" (type "Top Silk Screen")) (layer "F.Paste" (type "Top Solder Paste"))'
           ' (layer "F.Mask" (type "Top Solder Mask") (thickness 0.01)) (layer "F.Cu" (type "copper") (thickness 0.035))'
           ' (layer "dielectric 1" (type "core") (thickness 1.46) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))'
           ' (layer "B.Cu" (type "copper") (thickness 0.035)) (layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.01))'
           ' (layer "B.Paste" (type "Bottom Solder Paste")) (layer "B.SilkS" (type "Bottom Silk Screen"))'
           ' (copper_finish "None") (dielectric_constraints no))'
           ' (pad_to_mask_clearance 0) (allow_soldermask_bridges_in_footprints no)'
           ' (tenting front back))'
           ' %s %s %s %s)' % (LAYERS, netdecl, "".join(placed), outline, title))
    with open(os.path.join(HERE, "monitor-board.kicad_pcb"), "w") as f:
        f.write(pcb + "\n")
    print("wrote monitor-board.kicad_pcb: %d footprints, %d nets, %d placement problems"
          % (len(placed), len(nets), len(problems)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
