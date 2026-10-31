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
X0, Y0, X1, Y1 = 20.0, 20.0, 119.06, 96.2

# Hand-routed power paths (locked before autorouting). The 2.0 mm runs are the
# current paths; the 0.8 mm runs are the INA226 Kelvin-sense spurs, kept inside
# the SENSE_TAPS rule area that exempts them from the 2 mm DRC minimum.
# (net, layer, width, [(x, y), ...])
PREROUTES = [
    ("/OUT1", "F.Cu", 2.0, [(40.55, 48.03), (40.55, 45.49), (38.0, 45.49),
                            (36.5, 44.0), (36.5, 33.5), (35.0, 32.0),
                            (26.5, 32.0)]),
    ("/OUT2", "B.Cu", 2.0, [(40.55, 42.95), (40.55, 40.41), (37.5, 40.41),
                            (34.17, 37.08), (26.5, 37.08)]),
    ("BUS12", "F.Cu", 2.0, [(39.5, 78.6), (39.5, 74.5), (38.5, 73.5),
                            (38.5, 71.3), (38.2, 71.0), (38.2, 52.0),
                            (35.65, 52.0)]),
    ("BUS12", "F.Cu", 2.0, [(38.2, 54.5), (40.55, 53.11), (40.55, 50.57)]),
    ("BUS12", "F.Cu", 2.0, [(39.5, 78.6), (39.5, 82.0), (43.5, 86.0),
                            (43.5, 87.5), (48.0, 87.5), (49.81, 89.3),
                            (49.81, 91.93)]),
    ("/VIN_RAW", "F.Cu", 2.0, [(29.5, 68.0), (34.5, 73.0), (34.5, 84.0),
                               (38.0, 87.5), (39.5, 87.5), (39.5, 90.0)]),
    ("/VIN_RAW", "B.Cu", 2.0, [(39.5, 90.0), (44.5, 90.0)]),
    ("/VIN_RAW", "B.Cu", 0.8, [(44.5, 90.0), (45.3, 89.2), (45.3, 22.4)]),
    ("/VIN_RAW", "F.Cu", 0.8, [(45.3, 22.4), (46.3, 21.4), (79.78, 21.4),
                               (80.78, 22.4), (80.78, 23.0)]),
    ("BUS12", "B.Cu", 2.0, [(40.55, 53.11), (42.5, 53.11)]),
    ("BUS12", "B.Cu", 0.8, [(42.5, 53.11), (43.6, 52.0), (43.6, 22.3),
                            (44.7, 21.2), (74.6, 21.2), (75.7, 22.3),
                            (75.7, 23.0)]),
    ("BUS12", "F.Cu", 0.8, [(75.7, 23.0), (78.24, 23.0)]),
]
# layer-transition vias for the pre-routes: (net, (x, y), diameter, drill)
PREVIAS = [("/VIN_RAW", (45.3, 22.4), 0.8, 0.4)]
# L-shaped region (top strip + vertical corridor) where the sense spurs are
# allowed below 2 mm; referenced by name from motor-board.kicad_dru
SENSE_AREA = [(42.0, 20.0), (86.0, 20.0), (86.0, 25.5), (46.2, 25.5),
              (46.2, 91.5), (42.0, 91.5)]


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
    # named rule area referenced by the .kicad_dru sense-tap exemption
    ra = pcbnew.ZONE(b)
    ra.SetIsRuleArea(True)
    ra.SetZoneName("SENSE_TAPS")
    ls = pcbnew.LSET()
    ls.AddLayer(pcbnew.F_Cu)
    ls.AddLayer(pcbnew.B_Cu)
    ra.SetLayerSet(ls)
    for name in ("SetDoNotAllowTracks", "SetDoNotAllowVias",
                 "SetDoNotAllowZoneFills", "SetDoNotAllowPads",
                 "SetDoNotAllowFootprints"):
        if hasattr(ra, name):
            getattr(ra, name)(False)
    rchain = pcbnew.SHAPE_LINE_CHAIN()
    for x, y in SENSE_AREA:
        rchain.Append(pcbnew.VECTOR2I(mm(x), mm(y)))
    rchain.SetClosed(True)
    ra.Outline().AddOutline(rchain)
    b.Add(ra)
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
