"""Audit locked motor trunks; resistance estimates exclude pads/contacts/planes."""
import json
from pathlib import Path
import pcbnew as p

root = Path(__file__).resolve().parents[1]
for directory in (root, root / 'four-layer-option'):
    board = p.LoadBoard(str(directory / 'motor-board.kicad_pcb'))
    rows = {}
    for net in ('VIN_RAW', 'BUS12', 'OUT1', 'OUT2', 'GND'):
        items = [t for t in board.GetTracks() if t.GetNetname() == net and t.IsLocked()]
        tracks = [t for t in items if t.Type() == p.PCB_TRACE_T]
        assert tracks, net
        widths = [p.ToMM(t.GetWidth()) for t in tracks]
        assert min(widths) >= 2.0, (net, widths)
        assert not any(t.Type() == p.PCB_VIA_T for t in items), net
        resistance = sum(1.724e-8 * p.ToMM(t.GetLength()) / (p.ToMM(t.GetWidth()) * 70e-6) for t in tracks)
        rows[net] = dict(minimum_width_mm=min(widths), summed_length_mm=round(sum(p.ToMM(t.GetLength()) for t in tracks), 3), summed_segment_resistance_mohm_20C=round(resistance * 1000, 3), loss_if_all_segments_carry_3_5A_W=round(resistance * 3.5**2, 4))
    report = dict(design_target_continuous_A=3.5, nominal_outer_copper_um=70,
        scope='Locked main trunks only. Segment sums are not network analysis. Excludes pads, sockets, solder joints, carrier and parallel pours. Not thermal qualification.',
        main_trunks=rows, R12_loss_at_3_5A_W=0.06125,
        qualification='Pending assembled-board thermal/load tests and mated socket rating verification.')
    (directory / 'reports/current-path-review.json').write_text(json.dumps(report, indent=2) + '\n')
    print(directory.name, json.dumps(rows))
