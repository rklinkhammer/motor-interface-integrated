#!/usr/bin/env python3
"""Build panel/dmotor-panel.kicad_pcb: one 2x3 V-cut panel carrying a full
vehicle set — 4x motor-board + 1x monitor-board — plus a 5th (spare)
motor-board filling the sixth cell so the panel has no void.

Both boards are 99.06 x 76.2 mm, so the grid shares straight edges and the
panel is V-cut compatible (all cuts run the full panel). 5 mm rails on all
sides. Run from the workspace root; requires kikit.
"""
import os

from kikit import panelize
from kikit.units import mm
import pcbnew

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOTOR = os.path.join(HERE, "motor-board", "motor-board.kicad_pcb")
MONITOR = os.path.join(HERE, "monitor", "monitor-board.kicad_pcb")
OUT = os.path.join(HERE, "panel", "dmotor-panel.kicad_pcb")

W, H = 99.06, 76.2       # both board outlines
X0, Y0 = 50.0, 50.0      # panel grid origin
FRAME = 5.0              # rail width


def cell(col, row):
    return pcbnew.VECTOR2I(int((X0 + col * W + W / 2) * 1e6),
                           int((Y0 + row * H + H / 2) * 1e6))


def main():
    panel = panelize.Panel(OUT)
    boards = [
        (MOTOR, 0, 0, "motor 0"), (MONITOR, 1, 0, "monitor"),
        (MOTOR, 0, 1, "motor 1"), (MOTOR, 1, 1, "motor 2"),
        (MOTOR, 0, 2, "motor 3"), (MOTOR, 1, 2, "motor spare"),
    ]
    for path, col, row, name in boards:
        panel.appendBoard(path, cell(col, row),
                          origin=panelize.Origin.Center,
                          tolerance=panelize.fromMm(3),
                          inheritDrc=False)
        print("placed", name)
    panel.makeFrame(panelize.fromMm(FRAME), panelize.fromMm(FRAME),
                    panelize.fromMm(0), panelize.fromMm(0))
    for i in range(3):               # vertical cuts: left, middle, right
        panel.addVCutV(panelize.fromMm(X0 + i * W))
    for j in range(4):               # horizontal cuts
        panel.addVCutH(panelize.fromMm(Y0 + j * H))
    panel.save()
    # kikit writes its own setup; copy the 2 oz stackup from the source board
    src = open(os.path.join(HERE, "motor-board", "motor-board.kicad_pcb")).read()
    i = src.find("(stackup")
    if i >= 0:
        depth = 0
        for j in range(i, len(src)):
            if src[j] == "(":
                depth += 1
            elif src[j] == ")":
                depth -= 1
                if depth == 0:
                    break
        stack = src[i:j + 1]
        ptxt = open(OUT).read()
        if "(stackup" not in ptxt:
            ptxt = ptxt.replace("(setup", "(setup " + stack + " ", 1)
            open(OUT, "w").write(ptxt)
    with open(os.path.join(HERE, "panel", "fp-lib-table"), "w") as f:
        f.write('(fp_lib_table\n  (version 7)\n'
                '  (lib (name "Pololu_Carriers")(type "KiCad")(uri "${KIPRJMOD}/../libraries/Pololu_Carriers.pretty")(options "")(descr ""))\n'
                '  (lib (name "Motor_Interface")(type "KiCad")(uri "${KIPRJMOD}/../libraries/Motor_Interface.pretty")(options "")(descr ""))\n)\n')
    print("wrote", OUT)


if __name__ == "__main__":
    main()
