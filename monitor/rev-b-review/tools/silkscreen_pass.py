#!/usr/bin/env python3
"""Silkscreen pass: collision-aware reference-designator placement.

Run on the routed board (after tools/route_board.py). For every footprint it
normalizes the reference text (1.0 mm, 0.15 mm stroke, horizontal) and moves
it to the nearest position around the part that does not collide with pads,
other silkscreen graphics, previously placed references or the board edge.
Mounting-hole references are hidden.
"""
import os
import sys

import pcbnew

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOARD = os.path.join(HERE, "monitor-board.kicad_pcb")
X0, Y0, X1, Y1 = 20.0, 20.0, 119.06, 96.2
EDGE = 0.8          # min distance of text bbox to board edge
GAP = 0.5          # margin between text bbox and obstacles
SIZE = 1.0
THICK = 0.15


def mm(v):
    return pcbnew.FromMM(v)


def tomm(v):
    return pcbnew.ToMM(v)


def rect_of(bb, margin=0.0):
    return (tomm(bb.GetLeft()) - margin, tomm(bb.GetTop()) - margin,
            tomm(bb.GetRight()) + margin, tomm(bb.GetBottom()) + margin)


def overlaps(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def main():
    b = pcbnew.LoadBoard(BOARD)
    obstacles = []  # rects of pads and silk graphics (both sides' silk)
    parts = {}
    for fp in b.GetFootprints():
        ref = fp.GetReference()
        rects = []
        for pad in fp.Pads():
            rects.append(rect_of(pad.GetBoundingBox(), 0.25))
        for g in fp.GraphicalItems():
            if g.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS):
                rects.append(rect_of(g.GetBoundingBox(), 0.1))
        obstacles.extend(rects)
        if rects:
            parts[ref] = (min(r[0] for r in rects), min(r[1] for r in rects),
                          max(r[2] for r in rects), max(r[3] for r in rects))
    for d in b.GetDrawings():
        if d.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS):
            obstacles.append(rect_of(d.GetBoundingBox(), 0.1))

    placed = []
    unresolved = []
    for fp in sorted(b.GetFootprints(), key=lambda f: f.GetReference()):
        ref = fp.GetReference()
        t = fp.Reference()
        # refs with no collision-free silk home (boxed in by the module
        # outline); position is on F.Fab for assembly
        HIDE = ("R2", "R14")
        if ref.startswith("H") or ref in HIDE:
            t.SetVisible(False)
            continue
        t.SetTextSize(pcbnew.VECTOR2I(mm(SIZE), mm(SIZE)))
        t.SetTextThickness(mm(THICK))
        # angle set after position search (may rotate 90 for narrow parts)
        w = 1.15 * SIZE * len(ref) + 0.6
        h = 1.7 * SIZE
        px0, py0, px1, py1 = parts[ref]
        cx, cy = (px0 + px1) / 2, (py0 + py1) / 2
        cands = []
        for ring in (0.0, 1.2, 2.4, 3.6):
            g = GAP + ring
            cands += [
                (cx, py0 - g - h / 2), (cx, py1 + g + h / 2),
                (px1 + g + w / 2, cy), (px0 - g - w / 2, cy),
                (px0 + w / 2, py0 - g - h / 2), (px1 - w / 2, py0 - g - h / 2),
                (px0 + w / 2, py1 + g + h / 2), (px1 - w / 2, py1 + g + h / 2),
                (px1 + g + w / 2, py0 + h / 2), (px1 + g + w / 2, py1 - h / 2),
                (px0 - g - w / 2, py0 + h / 2), (px0 - g - w / 2, py1 - h / 2),
            ]
        pos = None
        rot_extra = 0
        for x, y in cands:
            r = (x - w / 2, y - h / 2, x + w / 2, y + h / 2)
            if r[0] < X0 + EDGE or r[1] < Y0 + EDGE or r[2] > X1 - EDGE or r[3] > Y1 - EDGE:
                continue
            rr = (r[0] - GAP, r[1] - GAP, r[2] + GAP, r[3] + GAP)
            if any(overlaps(rr, o) for o in obstacles) or \
               any(overlaps(rr, p) for p in placed):
                continue
            pos = (x, y, r)
            break
        if pos is None:
            # vertical-text fallback beside tall narrow parts
            vw, vh = h, w
            vcands = []
            for ring in (0.0, 1.2, 2.4):
                g = GAP + ring
                vcands += [
                    (px0 - g - vw / 2, cy), (px1 + g + vw / 2, cy),
                    (px0 - g - vw / 2, py0 + vh / 2), (px1 + g + vw / 2, py0 + vh / 2),
                    (px0 - g - vw / 2, py1 - vh / 2), (px1 + g + vw / 2, py1 - vh / 2),
                ]
            for x, y in vcands:
                r = (x - vw / 2, y - vh / 2, x + vw / 2, y + vh / 2)
                if r[0] < X0 + EDGE or r[1] < Y0 + EDGE or r[2] > X1 - EDGE or r[3] > Y1 - EDGE:
                    continue
                rr = (r[0] - GAP, r[1] - GAP, r[2] + GAP, r[3] + GAP)
                if any(overlaps(rr, o) for o in obstacles) or \
                   any(overlaps(rr, p) for p in placed):
                    continue
                pos = (x, y, r)
                rot_extra = 90
                break
        if pos is None:
            unresolved.append(ref)
            rot_extra = 0
            pos = (cx, py0 - GAP - h / 2,
                   (cx - w / 2, py0 - GAP - h, cx + w / 2, py0 - GAP))
        t.SetTextAngle(pcbnew.EDA_ANGLE(-fp.GetOrientationDegrees() + rot_extra,
                                        pcbnew.DEGREES_T))
        t.SetPosition(pcbnew.VECTOR2I(mm(pos[0]), mm(pos[1])))
        placed.append(pos[2])

    pcbnew.SaveBoard(BOARD, b)
    print("silkscreen pass: %d references placed, %d unresolved%s"
          % (len(placed), len(unresolved),
             (" (%s)" % ", ".join(unresolved)) if unresolved else ""))
    return 1 if unresolved else 0


if __name__ == "__main__":
    sys.exit(main())
