#!/usr/bin/env python3
"""Place Rev B with fixed legacy holes, accessible controls and 2oz stackup.

Requires pcbnew and ortools. Packing includes component courtyards plus service
space; tries 100mm first, then extends only X. No legacy files are written.
"""
import json, math, re
from pathlib import Path
import xml.etree.ElementTree as ET
import pcbnew as p
from ortools.sat.python import cp_model
import pcb_base as base

HERE=Path(__file__).resolve().parents[1]
base.PRJ_FP=str(HERE.parents[1]/'libraries')
original_path=base.fp_path
def path(fpid):
    if fpid.startswith('Review:'): return str(HERE/'Review.pretty'/(fpid.split(':')[1]+'.kicad_mod'))
    return original_path(fpid)
base.fp_path=path
mm=p.FromMM
comps,nets,pinnet=base.load_netlist()
FIXED={
 'J1':(25.6,73,270), 'J2':(31.0,35,270), 'J5':(25.6,48,270),
 'U1':(59.6,62.5,180), 'R12':(33.3,90.5,0),
 'C1':(39.2,74,0), 'C9':(57,75,0), 'C10':(59,66,0),
 'U3':(42,24,90),
 'C2':(35.65,52,90), 'U2':(43,83,0), 'C8':(41,65.5,0), 'C7':(53,84,0),
}
# Aligned normal/bench selectors, with room to read and extract shunts.
for i in range(5):
    FIXED['JP%d'%(3+i)]=(76,38+i*9,90)
    FIXED['JP%d'%(16+i)]=(94,38+i*9,90)

def fp_load(fpid):
    fn=Path(path(fpid))
    return p.FootprintLoad(str(fn.parent),fn.stem)

def bounds(ref,fp,rot):
    fp.SetOrientationDegrees(rot)
    boxes=[g.GetBoundingBox() for g in fp.GraphicalItems() if g.GetLayer()==p.F_CrtYd]
    if not boxes: boxes=[q.GetBoundingBox() for q in fp.Pads()]
    x0=min(p.ToMM(b.GetLeft()) for b in boxes); y0=min(p.ToMM(b.GetTop()) for b in boxes)
    x1=max(p.ToMM(b.GetRight()) for b in boxes); y1=max(p.ToMM(b.GetBottom()) for b in boxes)
    if ref=='U3': x0,y0,x1,y1=-3,-3.5,20.78,3.5
    # Header labels are integral to bench usability, not squeezed into leftovers.
    if ref.startswith(('JP','TP')): y0-=2.4; x0-=0.4; x1+=0.4
    if ref.startswith('TP'): x1=max(x1,x0+9)
    return (x0-.25,y0-.25,x1+.25,y1+.25)

rotation={r:(90 if r.startswith(('JP','TP')) else 0) for r in comps}
rotation.update({r:v[2] for r,v in FIXED.items()})
rotation['J3']=0; rotation['J4']=0
fps={r:fp_load(c[0]) for r,c in comps.items()}
bbs={r:bounds(r,fps[r],rotation[r]) for r in comps}

def solve(length):
    model=cp_model.CpModel(); xs={};ys={}; ix=[];iy=[]; costs=[]
    # 0.5mm placement grid. Fixed footprints retain exact pad coordinates.
    for ref,bb in bbs.items():
        w=math.ceil((bb[2]-bb[0])*2); h=math.ceil((bb[3]-bb[1])*2)
        if ref in FIXED:
            px,py,_=FIXED[ref]; x=math.floor((px+bb[0])*2); y=math.floor((py+bb[1])*2)
            xv=model.new_int_var(x,x,ref+'x');yv=model.new_int_var(y,y,ref+'y')
            w=math.ceil((px+bb[2])*2)-x;h=math.ceil((py+bb[3])*2)-y
        else:
            xv=model.new_int_var(42,int((20+length)*2)-w-2,ref+'x')
            yv=model.new_int_var(43,188-h,ref+'y')
            # All service and resistor fields on the logic side of the carrier.
            if ref not in ('C2','D1','TP3','TP4','TP18'):
                model.add(xv>=123)
            if ref in ('J3','J4'): model.add(xv>=int((20+length)*2)-18)
            # Keep VM clamp and bypass adjacent to the carrier, not in a remote corner.
            if ref=='D2': model.add(xv<=154); model.add(yv>=155)
        xs[ref]=xv;ys[ref]=yv
        ix.append(model.new_fixed_size_interval_var(xv,w,ref+'ix'))
        iy.append(model.new_fixed_size_interval_var(yv,h,ref+'iy'))
        if ref not in FIXED:
            targetx=140 if ref.startswith('R') else 220
            targety=100
            if ref=='C3':targetx,targety=126,110
            if ref=='C4':targetx,targety=125,48
            dx=model.new_int_var(0,500,ref+'dx');dy=model.new_int_var(0,500,ref+'dy')
            model.add_abs_equality(dx,xv-targetx);model.add_abs_equality(dy,yv-targety)
            costs.extend([dx,dy])
    for ref,(x,y) in base.HOLES.items():
        ix.append(model.new_fixed_size_interval_var(round((x-4)*2),16,ref+'ix'))
        iy.append(model.new_fixed_size_interval_var(round((y-4)*2),16,ref+'iy'))
    model.add_no_overlap_2d(ix,iy)
    model.minimize(sum(costs))
    solver=cp_model.CpSolver();solver.parameters.max_time_in_seconds=40;solver.parameters.stop_after_first_solution=True
    solver.parameters.num_search_workers=8;solver.parameters.random_seed=23
    status=solver.solve(model)
    print('Outline',length,'x75:',solver.status_name(status),flush=True)
    if status not in (cp_model.OPTIMAL,cp_model.FEASIBLE):return None,solver.status_name(status)
    place={}
    for ref in comps:
        if ref in FIXED:place[ref]=FIXED[ref]
        else:place[ref]=(solver.value(xs[ref])/2-bbs[ref][0],solver.value(ys[ref])/2-bbs[ref][1],rotation[ref])
    return place,solver.status_name(status)

def main():
    attempts=[]
    import sys
    if '--reuse' in sys.argv:
        saved=json.loads((HERE/'placement.json').read_text())
        length=saved['outline'][0];place=saved['placements'];attempts=saved['attempts']
        place.update(FIXED)
    else:
        for length in (100,110,120,130,140):
            place,status=solve(length);attempts.append({'length_mm':length,'status':status})
            if place:break
    if not place:raise SystemExit('No serviceable placement found')
    (HERE/'placement.json').write_text(json.dumps({'outline':[100 if length==100 else length,75],
        'attempts':attempts,'placements':place,'mounting_holes':base.HOLES},indent=2)+'\n')
    # Existing serializer is retained for footprint fidelity; custom geometry
    # validation above replaces its text-inclusive bounding-box heuristic.
    base.PLACE=place;base.X1=20+length
    base.main()
    board=HERE/'motor-board.kicad_pcb'
    raw=board.read_text().replace('(thickness 0.035)','(thickness 0.070)').replace('(thickness 1.46)','(thickness 1.44)')
    raw=raw.replace('DMOTOR motor-board rev A','DMOTOR REV B REVIEW / 2oz')
    board.write_text(raw)
    b=p.LoadBoard(str(board))
    nodes={c.get('ref'):c for c in ET.parse(HERE/'netlist.xml').getroot().iter('comp')}
    root='a7c0a9f2-5f05-4bd0-9b1b-2f6d1a3e8c01'
    for fp in b.GetFootprints():
        ref=fp.GetReference()
        fp.Value().SetVisible(False)
        if ref in nodes:
            node=nodes[ref]; kp=p.KIID_PATH()
            for uid in [root]+node.find('sheetpath').get('tstamps').strip('/').split('/')+[node.find('tstamps').text]:
                kp.push_back(p.KIID(uid))
            fp.SetPath(kp); fp.SetSheetname(node.find('sheetpath').get('names'))
            fp.SetDNP(ref in ('D1','D2'))
        else:fp.SetBoardOnly(True)
        for pad in fp.Pads():
            if ref=='R12':pad.SetLocalClearance(mm(.2))
    p.SaveBoard(str(board),b)
    print('SAVED',board,flush=True)

if __name__=='__main__':main()
