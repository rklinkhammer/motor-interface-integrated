#!/usr/bin/env python3
"""Conservative two-layer grid completion for native-DRC remaining connections.

Does not ignore clearance errors: native DRC must run again after every pass.
Ground zones are refilled separately. No fabrication artifacts are exported.
"""
import heapq,json,math,sys
from pathlib import Path
import numpy as np
import pcbnew as p

HERE=Path(__file__).resolve().parents[1]
STEP=.05
X0,Y0=20,20
dims=json.loads((HERE/'placement.json').read_text())['outline'];X1=X0+dims[0];Y1=Y0+dims[1]
NX=int((X1-X0)/STEP)+1;NY=int((Y1-Y0)/STEP)+1
mm=p.FromMM

def coords(pos):return p.ToMM(pos.x),p.ToMM(pos.y)

def mask_segment(mask,a,c,r):
    lo=max(0,int(math.floor((min(a[0],c[0])-r-X0)/STEP)));hi=min(NX-1,int(math.ceil((max(a[0],c[0])+r-X0)/STEP)))
    ly=max(0,int(math.floor((min(a[1],c[1])-r-Y0)/STEP)));hy=min(NY-1,int(math.ceil((max(a[1],c[1])+r-Y0)/STEP)))
    if hi<lo or hy<ly:return
    xx=X0+np.arange(lo,hi+1)[None,:]*STEP;yy=Y0+np.arange(ly,hy+1)[:,None]*STEP
    dx=c[0]-a[0];dy=c[1]-a[1];length=dx*dx+dy*dy
    t=np.clip(((xx-a[0])*dx+(yy-a[1])*dy)/length,0,1) if length else 0
    dd=(xx-(a[0]+t*dx))**2+(yy-(a[1]+t*dy))**2
    mask[ly:hy+1,lo:hi+1] |= dd<=r*r

def mask_rect(mask,fp,r):
    bb=fp.GetBoundingBox()
    lo=max(0,int(math.floor((p.ToMM(bb.GetLeft())-r-X0)/STEP)));hi=min(NX-1,int(math.ceil((p.ToMM(bb.GetRight())+r-X0)/STEP)))
    ly=max(0,int(math.floor((p.ToMM(bb.GetTop())-r-Y0)/STEP)));hy=min(NY-1,int(math.ceil((p.ToMM(bb.GetBottom())+r-Y0)/STEP)))
    xx=X0+np.arange(lo,hi+1)[None,:]*STEP;yy=Y0+np.arange(ly,hy+1)[:,None]*STEP
    dx=np.maximum(np.maximum(p.ToMM(bb.GetLeft())-xx,xx-p.ToMM(bb.GetRight())),0)
    dy=np.maximum(np.maximum(p.ToMM(bb.GetTop())-yy,yy-p.ToMM(bb.GetBottom())),0)
    mask[ly:hy+1,lo:hi+1] |= dx*dx+dy*dy<=r*r

def obstacles(b,net,width):
    blocked=np.zeros((2,NY,NX),dtype=bool);vb=np.zeros((NY,NX),dtype=bool)
    for t in b.GetTracks():
        if t.GetNetname()==net:continue
        clearance=.5 if net in ('VBAT','+5V','+3V3') or t.GetNetname() in ('VBAT','+5V','+3V3') else .4
        a=coords(t.GetStart());c=coords(t.GetEnd());r=p.ToMM(t.GetWidth(p.F_Cu) if t.Type()==p.PCB_VIA_T else t.GetWidth())/2
        if t.Type()==p.PCB_VIA_T:
            for layer in range(2):mask_segment(blocked[layer],a,a,r+clearance+width/2+.005)
            mask_segment(vb,a,a,r+clearance+.3+.005)
        else:
            layer=0 if t.GetLayer()==p.F_Cu else 1
            mask_segment(blocked[layer],a,c,r+clearance+width/2+.005)
            mask_segment(vb,a,c,r+clearance+.3+.005)
    for fp in b.GetFootprints():
        for pad in fp.Pads():
            if pad.GetNetname()==net:continue
            clearance=.5 if net in ('VBAT','+5V','+3V3') or pad.GetNetname() in ('VBAT','+5V','+3V3') else .4
            pos=coords(pad.GetPosition());size=pad.GetSize()
            if pad.GetShape()==p.PAD_SHAPE_OVAL:
                bb=pad.GetBoundingBox();sx=p.ToMM(bb.GetWidth());sy=p.ToMM(bb.GetHeight());r=min(sx,sy)/2
                dx=max(sx-sy,0)/2;dy=max(sy-sx,0)/2;a=(pos[0]-dx,pos[1]-dy);c=(pos[0]+dx,pos[1]+dy)
                for layer in range(2):
                    if pad.IsOnLayer(p.F_Cu if layer==0 else p.B_Cu):mask_segment(blocked[layer],a,c,r+clearance+width/2+.005)
                mask_segment(vb,a,c,r+clearance+.3+.005)
            elif pad.GetShape()==p.PAD_SHAPE_CIRCLE:
                r=p.ToMM(size.x)/2
                for layer in range(2):
                    if pad.IsOnLayer(p.F_Cu if layer==0 else p.B_Cu):mask_segment(blocked[layer],pos,pos,r+clearance+width/2+.005)
                mask_segment(vb,pos,pos,r+clearance+.3+.005)
            else:
                for layer in range(2):
                    if pad.IsOnLayer(p.F_Cu if layer==0 else p.B_Cu):mask_rect(blocked[layer],pad,clearance+width/2+.005)
                mask_rect(vb,pad,clearance+.3+.005)
    edge=math.ceil((.5+width/2+.05)/STEP)
    blocked[:,:edge,:]=True;blocked[:,-edge:,:]=True;blocked[:,:,:edge]=True;blocked[:,:,-edge:]=True
    ve=math.ceil(1.0/STEP);vb[:ve,:]=True;vb[-ve:,:]=True;vb[:,:ve]=True;vb[:,-ve:]=True
    return blocked,vb

def grid(x,y):return round((x-X0)/STEP),round((y-Y0)/STEP)
def loc(x,y):return X0+x*STEP,Y0+y*STEP

def search(block,vb,start,goal,slayers,glayers):
    sx,sy=grid(*start);gx,gy=grid(*goal)
    def idx(x,y,l):return (l*NY+y)*NX+x
    def unpack(i):x=i%NX;i//=NX;return x,i%NY,i//NY
    goals={idx(gx,gy,l) for l in glayers}
    costs={};prev={};queue=[]
    for l in slayers:
        if not block[l,sy,sx]:
            i=idx(sx,sy,l);costs[i]=0;heapq.heappush(queue,(0,0,i))
    visits=0
    while queue:
        _,g,i=heapq.heappop(queue)
        if g!=costs.get(i):continue
        if i in goals:
            chain=[i]
            while i in prev:i=prev[i];chain.append(i)
            return [unpack(i) for i in reversed(chain)]
        visits+=1
        if visits>8000000:return None
        x,y,l=unpack(i)
        for dx,dy,cost in [(1,0,10),(-1,0,10),(0,1,10),(0,-1,10),(1,1,14),(1,-1,14),(-1,1,14),(-1,-1,14),(0,0,120)]:
            xx=x+dx;yy=y+dy;ll=1-l if dx==dy==0 else l
            if not(0<=xx<NX and 0<=yy<NY) or block[ll,yy,xx]:continue
            if ll!=l and vb[y,x]:continue
            if dx and dy and (block[l,y,xx] or block[l,yy,x]):continue
            j=idx(xx,yy,ll);gg=g+cost
            if gg>=costs.get(j,10**20):continue
            costs[j]=gg;prev[j]=i
            ddx=abs(xx-gx);ddy=abs(yy-gy);h=10*max(ddx,ddy)+4*min(ddx,ddy)
            heapq.heappush(queue,(gg+2*h,gg,j))
    return None

def main():
    b=p.LoadBoard(str(HERE/'monitor-board.kicad_pcb'))
    items={t.m_Uuid.AsString():t for t in b.GetTracks()}
    items.update({pad.m_Uuid.AsString():pad for f in b.GetFootprints() for pad in f.Pads()})
    report=json.loads((Path(sys.argv[1]) if len(sys.argv)>1 else HERE/'reports/drc.json').read_text())
    results=[]
    for error in report['unconnected_items']:
        ai,ci=error['items'][:2];a=items.get(ai['uuid']);c=items.get(ci['uuid'])
        if a is None or c is None:continue
        net=a.GetNetname()
        start=(ai['pos']['x'],ai['pos']['y']);goal=(ci['pos']['x'],ci['pos']['y'])
        width=error.get('width_mm',.8 if net in ('VBAT','+5V','+3V3') else .4 if net=='GND' else .2)
        block,vb=obstacles(b,net,width)
        def layers(item, xy):
            pos=p.VECTOR2I(mm(xy[0]),mm(xy[1]))
            for fp in b.GetFootprints():
                for pad in fp.Pads():
                    if pad.GetNetname()==net and pad.GetPosition()==pos and pad.IsOnLayer(p.F_Cu) and pad.IsOnLayer(p.B_Cu):return [0,1]
            return [l for l,id in enumerate((p.F_Cu,p.B_Cu)) if item.IsOnLayer(id)]
        route=search(block,vb,start,goal,layers(a,start),layers(c,goal))
        if not route:
            print('NO PATH',net,start,goal,flush=True);results.append({'net':net,'routed':False});continue
        points=[(start[0],start[1],route[0][2])]+[(loc(x,y)[0],loc(x,y)[1],l) for x,y,l in route]+[(goal[0],goal[1],route[-1][2])]
        # Collapse collinear steps but retain layer transitions.
        simple=[]
        for q in points:
            while len(simple)>=2 and simple[-2][2]==simple[-1][2]==q[2]:
                u,v=simple[-2:]
                if abs((v[0]-u[0])*(q[1]-v[1])-(v[1]-u[1])*(q[0]-v[0]))>1e-6:break
                simple.pop()
            simple.append(q)
        for u,v in zip(simple,simple[1:]):
            if u[2]!=v[2]:
                t=p.PCB_VIA(b);t.SetPosition(p.VECTOR2I(mm(u[0]),mm(u[1])));t.SetWidth(mm(1.2 if width>=1 else .6));t.SetDrill(mm(.6 if width>=1 else .4))
            else:
                if math.hypot(v[0]-u[0],v[1]-u[1])<1e-6:continue
                t=p.PCB_TRACK(b);t.SetStart(p.VECTOR2I(mm(u[0]),mm(u[1])));t.SetEnd(p.VECTOR2I(mm(v[0]),mm(v[1])))
                t.SetWidth(mm(width));t.SetLayer(p.F_Cu if u[2]==0 else p.B_Cu)
            t.SetNet(b.GetNetsByName()[net]);b.Add(t)
        print('ROUTED',net,len(simple),'points',flush=True);results.append({'net':net,'routed':True,'width_mm':width})
    p.SaveBoard(str(HERE/'monitor-board.kicad_pcb'),b)
    (HERE/'reports/route-completion.json').write_text(json.dumps(results,indent=2)+'\n')

if __name__=='__main__':main()
