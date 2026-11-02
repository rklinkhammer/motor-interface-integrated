#!/usr/bin/env python3
"""Route motor-board.kicad_pcb with freerouting and post-process.

Pipeline (run from motor-board/ after tools/gen_pcb.py):
 1. Load the placed board, temporarily inset Edge.Cuts by EDGE_INSET so the
    autorouter honors the copper-to-edge clearance, export Specctra DSN.
 2. Run freerouting headless.
 3. Import the session into the real (uninset) board.
 4. Widen any sub-2 mm segments of the power nets back to 2.0 mm (freerouting
    necks down at pad entries even where a full-width entry is legal).
 5. Add GND pours on both copper layers and fill.
"""
import os
import subprocess
import sys

import pcbnew

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOARD = os.path.join(HERE, "motor-board.kicad_pcb")
DSN = os.path.join(HERE, "motor-board.dsn")
SES = os.path.join(HERE, "motor-board.ses")
JAR = os.path.expanduser(
    "~/.local/share/kicad/10.0/3rdparty/plugins/app_freerouting_kicad-plugin/"
    "jar/freerouting-2.5.0.jar")
EDGE_INSET = 0.65
POWER_NETS = ("/VIN_RAW", "BUS12", "/OUT1", "/OUT2")
X0, Y0, X1, Y1 = 20.0, 20.0, 120.0, 95.0

# Hand-routed power paths (locked before autorouting), all 2.0 mm current
# paths. The INA226 sense lines (SNS_HI/SNS_LO) are ordinary signal nets from
# the 13FPR005E's dedicated Kelvin leads and are left to the autorouter.
# (net, layer, width, [(x, y), ...])
PREROUTES = [
    # Widths maximized 2026-11-01. The carrier's power connections are PAD
    # PAIRS (VIN x2 / OUT1 x2 / OUT2 x2, 2.54 mm pitch, same net): each
    # trace arrives on the PAIR CENTERLINE spanning both pads at once
    # (4.3 mm wide - the nearest different-net pad is then 2.54+1.27 mm
    # away), which removes the old 2.0 mm necks inside the column entirely.
    # Remaining necks: 2.4 beside U2's TO-220 pins, 2.5 on the edge-pinched
    # bottom trunk, 2.0 only at the C2 tie and the Kelvin-sense approach.
    ("/OUT1", "F.Cu", 4.3, [(40.55, 46.76), (39.2, 46.76)]),
    ("/OUT1", "F.Cu", 3.0, [(39.2, 46.76), (36.5, 43.0)]),
    ("/OUT1", "F.Cu", 3.5, [(36.5, 43.0), (36.5, 33.5),
                            (35.0, 33.4), (26.5, 33.4)]),
    ("/OUT2", "B.Cu", 4.3, [(40.55, 41.68), (39.0, 41.68)]),
    ("/OUT2", "B.Cu", 3.5, [(39.0, 41.68), (34.17, 38.48), (26.5, 38.48)]),
    # 12 V input from J1 down to the shunt current-in pad (R12.1)
    ("/VIN_RAW", "F.Cu", 3.0, [(29.5, 67.5), (34.5, 72.5), (34.5, 87.5)]),
    ("/VIN_RAW", "F.Cu", 2.0, [(34.5, 87.5), (34.5, 89.3), (33.3, 90.5)]),
    # BUS12 trunk: shunt -> C1 -> carrier VIN pair + C2
    ("BUS12", "B.Cu", 3.5, [(66.60, 90.5), (66.60, 88.0), (44.0, 88.0),
                            (39.5, 83.5), (39.5, 72.8), (39.2, 72.5)]),
    ("BUS12", "B.Cu", 2.5, [(66.60, 90.5), (67.8, 91.9), (67.8, 93.2),
                            (99.0, 93.2), (101.0, 91.2), (101.0, 75.0)]),
    ("BUS12", "B.Cu", 2.4, [(101.0, 75.0), (101.0, 70.0)]),
    ("BUS12", "B.Cu", 2.4, [(101.0, 70.0), (101.0, 64.0), (99.0, 62.0)]),
    ("BUS12", "B.Cu", 3.5, [(45.0, 88.0), (45.0, 84.0)]),
    ("BUS12", "F.Cu", 4.3, [(40.55, 51.84), (37.5, 51.84)]),
    ("BUS12", "F.Cu", 2.0, [(37.5, 51.84), (35.65, 52.0)]),
    ("BUS12", "F.Cu", 3.5, [(37.5, 51.84), (37.5, 70.5), (39.2, 72.5)]),
]
# layer-transition vias for the pre-routes: (net, (x, y), diameter, drill).
# None needed: the power trunk changes layers only through THT pads.
PREVIAS = []
# Solid copper zones at the shunt terminals (2026-11-01): each zone subsumes
# its current pad (the square '+' pad included) and merges the trace end
# caps into one area, while the zone filler automatically keeps Power-class
# clearance around the co-located net-tie Kelvin sense pads - the reason
# the trace entries previously had to neck down. Higher priority than the
# GND pours. (net, layer, [(x, y), ...])
POWER_ZONES = [
    ("/VIN_RAW", "F.Cu", [(31.5, 85.5), (36.2, 85.5), (36.2, 93.5),
                          (31.5, 93.5)]),
    ("BUS12", "B.Cu", [(62.5, 85.5), (68.6, 85.5), (68.6, 93.5),
                       (62.5, 93.5)]),
]


def mm(v):
    return pcbnew.FromMM(v)


def add_preroutes():
    b = pcbnew.LoadBoard(BOARD)
    nets = b.GetNetsByName()
    layers = {"F.Cu": pcbnew.F_Cu, "B.Cu": pcbnew.B_Cu}
    n = 0
    for net, layer, width, pts in PREROUTES:
        for a, c in zip(pts, pts[1:]):
            t = pcbnew.PCB_TRACK(b)
            t.SetStart(pcbnew.VECTOR2I(mm(a[0]), mm(a[1])))
            t.SetEnd(pcbnew.VECTOR2I(mm(c[0]), mm(c[1])))
            t.SetWidth(mm(width))
            t.SetLayer(layers[layer])
            t.SetNet(nets[net])
            t.SetLocked(True)
            b.Add(t)
            n += 1
    for net, (x, y), dia, drill in PREVIAS:
        v = pcbnew.PCB_VIA(b)
        v.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
        v.SetWidth(mm(dia))
        v.SetDrill(mm(drill))
        v.SetNet(nets[net])
        v.SetLocked(True)
        b.Add(v)
        n += 1
    pcbnew.SaveBoard(BOARD, b)
    print("pre-routed %d locked power segments" % n)


def ensure_netclasses():
    """pcbnew.SaveBoard rewrites the .kicad_pro with defaults, so re-assert
    the net classes every time before the DSN export reads the project."""
    import json
    pro = os.path.join(HERE, "motor-board.kicad_pro")
    p = json.load(open(pro))
    p["net_settings"]["classes"] = [
        {"name": "Default", "clearance": 0.2, "track_width": 0.3,
         "via_diameter": 0.8, "via_drill": 0.4, "priority": 2147483647},
        {"name": "Power", "clearance": 0.3, "track_width": 2.0,
         "via_diameter": 1.2, "via_drill": 0.6, "priority": 1},
        {"name": "Gnd", "clearance": 0.2, "track_width": 0.8,
         "via_diameter": 0.8, "via_drill": 0.4, "priority": 2},
        {"name": "Supply", "clearance": 0.2, "track_width": 0.5,
         "via_diameter": 0.8, "via_drill": 0.4, "priority": 3},
    ]
    p["net_settings"]["netclass_patterns"] = [
        {"netclass": "Power", "pattern": pat} for pat in
        ("/OUT1", "/OUT2", "BUS12", "/VIN_RAW")
    ] + [{"netclass": "Gnd", "pattern": "GND"}] + [
        {"netclass": "Supply", "pattern": pat} for pat in
        ("+5V", "+3V3", "FPGA_3V3")
    ]
    json.dump(p, open(pro, "w"), indent=2)


def export_dsn():
    ensure_netclasses()
    b = pcbnew.LoadBoard(BOARD)
    for d in b.GetDrawings():
        if d.GetLayer() == pcbnew.Edge_Cuts and d.GetClass() == "PCB_SHAPE":
            d.SetStart(pcbnew.VECTOR2I(mm(X0 + EDGE_INSET), mm(Y0 + EDGE_INSET)))
            d.SetEnd(pcbnew.VECTOR2I(mm(X1 - EDGE_INSET), mm(Y1 - EDGE_INSET)))
    if not pcbnew.ExportSpecctraDSN(b, DSN):
        raise SystemExit("DSN export failed")
    print("DSN exported (outline inset %.2f mm, not saved)" % EDGE_INSET)


def run_freerouting():
    cmd = ["java", "-jar", JAR, "-de", DSN, "-do", SES, "-mp", "50",
           "--gui.enabled=false"]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    out = r.stdout + r.stderr
    tail = "\n".join(out.splitlines()[-3:])
    print(tail)
    if "state: COMPLETED" not in out:
        raise SystemExit("freerouting job did not complete")


def import_and_finish():
    b = pcbnew.LoadBoard(BOARD)
    if not pcbnew.ImportSpecctraSES(b, SES):
        raise SystemExit("SES import failed")
    gnd = b.GetNetsByName()["GND"]
    # solid zone connection for all GND pads except the J2 motor terminal:
    # the motor return flows through the pour into J1/carrier GND pads, and
    # boxed-in passives otherwise starve their thermal spokes
    for fp in b.GetFootprints():
        if fp.GetReference() != "J2":
            for pad in fp.Pads():
                if pad.GetNetname() == "GND":
                    pad.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
    layer_ids = {"F.Cu": pcbnew.F_Cu, "B.Cu": pcbnew.B_Cu}
    nets = b.GetNetsByName()
    for netname, lname, pts in POWER_ZONES:
        z = pcbnew.ZONE(b)
        z.SetLayer(layer_ids[lname])
        z.SetNet(nets[netname])
        chain = pcbnew.SHAPE_LINE_CHAIN()
        for x, y in pts:
            chain.Append(pcbnew.VECTOR2I(mm(x), mm(y)))
        chain.SetClosed(True)
        z.Outline().AddOutline(chain)
        z.SetAssignedPriority(2)
        z.SetLocalClearance(mm(0.3))
        z.SetMinThickness(mm(0.25))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
        b.Add(z)
    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
        z = pcbnew.ZONE(b)
        z.SetLayer(layer)
        z.SetNet(gnd)
        chain = pcbnew.SHAPE_LINE_CHAIN()
        for x, y in ((X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)):
            chain.Append(pcbnew.VECTOR2I(mm(x), mm(y)))
        chain.SetClosed(True)
        z.Outline().AddOutline(chain)
        z.SetLocalClearance(mm(0.3))
        z.SetMinThickness(mm(0.25))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        z.SetThermalReliefGap(mm(0.3))
        z.SetThermalReliefSpokeWidth(mm(1.0))
        b.Add(z)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    # freerouting occasionally leaves a via whose connected tracks are all on
    # one layer (DRC via_dangling); removing it never breaks continuity since
    # same-layer tracks meeting at the via point stay joined. GND vias are
    # kept (they may legitimately bond track to the opposite-layer pour).
    conn = b.GetConnectivity()
    for via in [x for x in list(b.GetTracks()) if x.Type() == pcbnew.PCB_VIA_T]:
        if via.IsLocked() or via.GetNetname() == "GND":
            continue
        layers = set()
        for item in conn.GetConnectedTracks(via):
            if item.Type() == pcbnew.PCB_TRACE_T:
                layers.add(item.GetLayer())
        if len(layers) <= 1:
            b.Remove(via)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    pcbnew.SaveBoard(BOARD, b)
    tracks = sum(1 for _ in b.GetTracks())
    locked = sum(1 for t in b.GetTracks() if t.IsLocked())
    print("routed board saved: %d tracks/vias (%d locked power segments)"
          % (tracks, locked))


if __name__ == "__main__":
    step = sys.argv[1] if len(sys.argv) > 1 else "all"
    if step == "all":
        # each pcbnew step needs a fresh process: the settings manager caches
        # the project, so .kicad_pro edits are otherwise ignored
        for s in ("preroute", "dsn", "route", "finish"):
            r = subprocess.run([sys.executable, os.path.abspath(__file__), s])
            if r.returncode:
                sys.exit(r.returncode)
        sys.exit(0)
    if step == "preroute":
        add_preroutes()
    elif step == "dsn":
        export_dsn()
    elif step == "route":
        run_freerouting()
    elif step == "finish":
        import_and_finish()
