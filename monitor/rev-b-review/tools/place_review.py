"""Pack monitor Rev B around dual-population connectors on original outline."""
from pathlib import Path
import json,math
import pcbnew as p
from ortools.sat.python import cp_model
R=Path(__file__).resolve().parents[1];b=p.LoadBoard(str(R/'monitor-board.kicad_pcb'));fps={f.GetReference():f for f in b.GetFootprints()};mm=p.FromMM
fixed_names={'U1','U3','U5','J1','J2','J10','J11','J8','J9','C1','C6','C7','D1','D2','R15','H1','H2','H3','H4'}
fixed={r:(p.ToMM(f.GetPosition().x),p.ToMM(f.GetPosition().y),f.GetOrientationDegrees()) for r,f in fps.items() if r in fixed_names}
fixed.update({'J3':(24.5,33.0,0),'J5':(115.5,33.0,0),'J4':(34.6,62,0),'J6':(106.4,62,0),'J7':(98.5,91.9,-90),'J1':(48,88,180),'J10':(57,90.2,0),'J11':(71,90.2,0),'J9':(112,80,0)})
model=cp_model.CpModel();xs={};ys={};bbs={};ix=[];iy=[];cost=[]
for r,f in fps.items():
 if r in fixed:f.SetOrientationDegrees(fixed[r][2])
 pos=f.GetPosition();boxes=[g.GetBoundingBox() for g in f.GraphicalItems() if g.GetLayer()==p.F_CrtYd];assert boxes,r
 bb=[min(q.GetLeft() for q in boxes)-pos.x,min(q.GetTop() for q in boxes)-pos.y,max(q.GetRight() for q in boxes)-pos.x,max(q.GetBottom() for q in boxes)-pos.y];x0,y0,x1,y1=[p.ToMM(v) for v in bb]
 # Allow text beside vertical passives; give other free parts an extra 0.2mm.
 if r not in fixed:x0-=.2;y0-=.2;x1+=.2;y1+=.2
 bbs[r]=(x0,y0,x1,y1)
 if r.startswith('H'):continue
 w=math.ceil((x1-x0)*100);h=math.ceil((y1-y0)*100)
 if r in fixed:
  xx=round((fixed[r][0]+x0)*100);yy=round((fixed[r][1]+y0)*100);x=model.new_int_var(xx,xx,r+'x');y=model.new_int_var(yy,yy,r+'y')
 else:
  gx=model.new_int_var(41,(11950-w)//50,r+'gx');gy=model.new_int_var(41,(9450-h)//50,r+'gy');x=model.new_int_var(2050,11950-w,r+'x');y=model.new_int_var(2050,9450-h,r+'y');model.add(x==gx*50);model.add(y==gy*50)
  for hx,hy in [(26,25.5),(114,25.5),(26,89.5),(114,89.5)]:
   flags=[model.new_bool_var(r+str(hx)+str(hy)+str(i)) for i in range(4)];model.add(x+w<=round((hx-4.6)*100)).only_enforce_if(flags[0]);model.add(x>=round((hx+4.6)*100)).only_enforce_if(flags[1]);model.add(y+h<=round((hy-4.6)*100)).only_enforce_if(flags[2]);model.add(y>=round((hy+4.6)*100)).only_enforce_if(flags[3]);model.add_bool_or(flags)
  dx=model.new_int_var(0,20000,r+'dx');dy=model.new_int_var(0,20000,r+'dy');model.add_abs_equality(dx,x-round((p.ToMM(pos.x)+x0)*100));model.add_abs_equality(dy,y-round((p.ToMM(pos.y)+y0)*100));cost.extend([dx,dy])
 xs[r]=x;ys[r]=y;ix.append(model.new_fixed_size_interval_var(x,w,r+'ix'));iy.append(model.new_fixed_size_interval_var(y,h,r+'iy'))
for r,a in fixed.items():
 for t,c in fixed.items():
  if r>=t or r.startswith('H') or t.startswith('H'):continue
  aa=bbs[r];cc=bbs[t]
  if max(a[0]+aa[0],c[0]+cc[0])<min(a[0]+aa[2],c[0]+cc[2]) and max(a[1]+aa[1],c[1]+cc[1])<min(a[1]+aa[3],c[1]+cc[3]):print('FIXED OVERLAP',r,t,flush=True)
model.add_no_overlap_2d(ix,iy);model.minimize(sum(cost));s=cp_model.CpSolver();s.parameters.max_time_in_seconds=45;s.parameters.num_search_workers=8;s.parameters.stop_after_first_solution=True
status=s.solve(model);print(s.status_name(status),flush=True)
if status not in (cp_model.FEASIBLE,cp_model.OPTIMAL):raise SystemExit(1)
place={}
for r,f in fps.items():
 x0,y0,_,_=bbs[r];x,y=fixed[r][:2] if r in fixed else (s.value(xs[r])/100-x0,s.value(ys[r])/100-y0);f.SetPosition(p.VECTOR2I(mm(x),mm(y)));place[r]=[x,y,f.GetOrientationDegrees()]
p.SaveBoard(str(R/'monitor-board.kicad_pcb'),b);(R/'placement.json').write_text(json.dumps({'outline':[100,75],'placements':place,'notes':'J4/J6 offset inward to clear original mounting holes; original hole positions and ESP32 footprint preserved.'},indent=2)+'\n')
