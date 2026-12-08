#!/usr/bin/env python3
"""Place compact Rev D, 100 x up-to-95mm, original J3/J4 and 8mm mounting grid.

Requires pcbnew and ortools. Courtyard/service-envelope packing fixes the
small debug bank beside the carrier, searching widths 75/83/91/95mm.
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
WIDTH=75
base.HOLES={'H1':(26,25.5),'H2':(114,25.5),'H3':(26,89.5),'H4':(114,89.5)}
FIXED={
 'J1':(25.6,73,270),'J2':(31,35,270),'J5':(25.6,48,270),
 'J3':(115.8,61.1,0),'J4':(115.8,32.6,0),
 'U1':(62.6,62.5,180),'U3':(45,24,90),'R12':(36.8,88,90),
 'C1':(42.75,81.5,0),'C2':(38.8,48,90),'C3':(66.5,53.5,270),'C4':(34,23.5,270),
 'J7':(72,32,0),'J8':(72,54,90),'J9':(26.325,83.6,90),'J6':(115.8,78.5,0),
 'JP3':(96,33,90),'JP4':(96,40,90),'JP5':(96,47,90),'JP6':(96,54,90),'JP7':(96,61,90),
 'JP8':(92,72,90),'JP9':(103,72,90),'JP10':(72,63,90),'JP11':(84,63,90),
 'JP14':(72,71,90),'JP15':(84,71,90),
}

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
    if ref=='J7':x1=16; y0-=3.5
    if ref in ('J8','J9'):y0-=3.0; y1+=2
    # Header labels are integral to bench usability, not squeezed into leftovers.
    if ref.startswith(('JP','TP')): y0-=2.4; x0-=0.4; x1+=0.4
    if ref.startswith('TP'): x1=max(x1,x0+9)
    return (x0-.25,y0-.25,x1+.25,y1+.25)

rotation={r:(90 if r.startswith(('JP','TP')) else 0) for r in comps}
rotation.update({r:v[2] for r,v in FIXED.items()})
rotation['J3']=0; rotation['J4']=0; rotation['U4']=90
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
            model.add(xv>=40);model.add(yv>=40);model.add(xv+w<=240);model.add(yv+h<=int((20+WIDTH)*2))
        else:
            xv=model.new_int_var(49,int((20+length)*2)-w-2,ref+'x')
            yv=model.new_int_var(43,int((20+WIDTH)*2)-2-h,ref+'y')
        xs[ref]=xv;ys[ref]=yv
        ix.append(model.new_fixed_size_interval_var(xv,w,ref+'ix'))
        iy.append(model.new_fixed_size_interval_var(yv,h,ref+'iy'))
        if ref not in FIXED:
            targetx=100 if ref.startswith('R') else 90
            targety=170
            if ref=='C3':targetx,targety=126,110
            if ref=='C4':targetx,targety=125,48
            dx=model.new_int_var(0,500,ref+'dx');dy=model.new_int_var(0,500,ref+'dy')
            model.add_abs_equality(dx,xv-targetx);model.add_abs_equality(dy,yv-targety)
            costs.extend([dx,dy])
    for ref,(x,y) in base.HOLES.items():
        ix.append(model.new_fixed_size_interval_var(round((x-5)*2),20,ref+'ix'))
        iy.append(model.new_fixed_size_interval_var(round((y-5)*2),20,ref+'iy'))
    # Keep both regulator bypass capacitors local to their respective pins.
    for cap,pinx in [('C8',0),('C7',5.08)]:
        dx=round(2*(bbs[cap][0]-bbs['U2'][0]+pinx))
        dy=round(2*(bbs[cap][1]-bbs['U2'][1]))
        model.add(xs[cap]-xs['U2']>=dx-12);model.add(xs[cap]-xs['U2']<=dx+12)
        model.add(ys[cap]-ys['U2']>=dy-12);model.add(ys[cap]-ys['U2']<=dy+12)
    # Horizontal 10mm diameter x16mm body, extending beyond carrier end.
    ix.append(model.new_fixed_size_interval_var(101,23,'cap_ix'))
    iy.append(model.new_fixed_size_interval_var(127,34,'cap_iy'))
    model.add_no_overlap_2d(ix,iy)
    model.minimize(sum(costs))
    solver=cp_model.CpSolver();solver.parameters.max_time_in_seconds=45;solver.parameters.stop_after_first_solution=False
    solver.parameters.num_search_workers=8;solver.parameters.random_seed=23
    status=solver.solve(model)
    print('Outline',length,'x'+str(WIDTH)+':',solver.status_name(status),flush=True)
    if status not in (cp_model.OPTIMAL,cp_model.FEASIBLE):return None,solver.status_name(status)
    place={}
    for ref in comps:
        if ref in FIXED:place[ref]=FIXED[ref]
        else:place[ref]=(solver.value(xs[ref])/2-bbs[ref][0],solver.value(ys[ref])/2-bbs[ref][1],rotation[ref])
    return place,solver.status_name(status)

def main():
    global WIDTH
    attempts=[]
    import sys
    if '--reuse' in sys.argv:
        saved=json.loads((HERE/'placement.json').read_text())
        length,WIDTH=saved['outline'];base.HOLES=saved['mounting_holes'];place=saved['placements'];attempts=saved['attempts']
        place.update(FIXED)
    else:
        length=100
        for WIDTH in (75,83,91,95):
            shift=0 if WIDTH==75 else 8 if WIDTH==83 else 16
            base.HOLES.update({'H3':(26,89.5+shift),'H4':(114,89.5+shift)})
            place,status=solve(length);attempts.append({'length_mm':length,'width_mm':WIDTH,'status':status})
            if place:break
    if not place:raise SystemExit('No serviceable placement found')
    (HERE/'placement.json').write_text(json.dumps({'outline':[length,WIDTH],
        'attempts':attempts,'placements':place,'mounting_holes':base.HOLES},indent=2)+'\n')
    # Existing serializer is retained for footprint fidelity; custom geometry
    # validation above replaces its text-inclusive bounding-box heuristic.
    base.PLACE=place;base.X1=20+length;base.Y1=20+WIDTH
    base.main()
    board=HERE/'motor-board.kicad_pcb'
    raw=board.read_text().replace('(thickness 0.035)','(thickness 0.070)').replace('(thickness 1.46)','(thickness 1.44)')
    raw=raw.replace('DMOTOR motor-board rev A','DMOTOR REV D REVIEW / 2oz')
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
