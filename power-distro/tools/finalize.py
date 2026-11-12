#!/usr/bin/env python3
"""Normalize imported symbols and lay out label-wired circuit, including offboard harness.
The Copilot capture and explicit pin-level intent are retained for provenance.
Native KiCad XML netlist is independently checked by validate.py.
"""
import json,re,uuid,csv,copy
from pathlib import Path
P=Path(__file__).resolve().parents[1]
def parse(s):
    ts=iter(re.findall(r'"(?:\\.|[^"\\])*"|\(|\)|[^\s()]+',s))
    def item(t):
        if t!='(': return t
        out=[]
        for t in ts:
            if t==')': return out
            out.append(item(t))
        raise ValueError('unclosed')
    return item(next(ts))
def dump(a): return '('+' '.join(map(dump,a))+')' if isinstance(a,list) else str(a)
def q(s):return json.dumps(str(s),ensure_ascii=False)
def kids(a,k):return [x for x in a if isinstance(x,list) and x and x[0]==k]
def one(a,k):return next(iter(kids(a,k)),None)
def val(x):return json.loads(x) if x.startswith('"') else x
def uid(s):return str(uuid.uuid5(uuid.NAMESPACE_URL,'dmotor/power-distro/'+s))
def prop(k,v,x,y,hide=False):return ['property',q(k),q(v),['at',x,y,0],['effects',['font',['size',1.27,1.27]],*([['hide','yes']] if hide else [])]]
root=parse((P/'tools/imported-layout.kicad_sch').read_text())
libs={val(x[1]):x for x in kids(one(root,'lib_symbols'),'symbol')}
refs={val(one(x,'property')[2]):x for x in kids(root,'symbol')}
intent=json.loads((P/'tools/imported-intent.json').read_text())
# Imported catalog pin types are not authoritative: correct known datasheet types.
for name,lib in libs.items():
    if not name.startswith('kicad-copilot:'):continue
    for sub in kids(lib,'symbol'):
        for pin in kids(sub,'pin'):
            number=val(one(pin,'number')[1])
            if name.endswith(':L7805CV') and number=='3':pin[1]='power_out'
            if name.endswith(':LM393P'):
                pin[1]='open_collector' if number in ['1','7'] else ('power_in' if number in ['4','8'] else 'input')
            if name.endswith(':TC4420CPA') and number in ['6','7']:pin[1]='passive' if number=='6' else 'output'
            if name.endswith(':EEUFR1C101'):
                one(pin,'at')[3]=270 if number=='1' else 90
# Rev B: all new discrete passives are through-hole, not SMD substitutes.
for c in intent:
    ref=c['designator']
    if ref in ['R1','R2','R3','R4','R5','R6','R7'] or ref in ['C1','C2','C3','C4','C6','C7']:
        lib=libs[val(one(refs[ref],'lib_id')[1])]
        is_r=ref.startswith('R')
        fp='Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal' if is_r else 'Capacitor_THT:C_Disc_D7.5mm_W2.5mm_P5.00mm'
        mpn=('AXIAL '+c['value']+' 1pct 0.25W') if is_r else ('K105M20X7RF53H5' if ref in ['C1','C2','C3','C4'] else 'K104K15X7RF5TH5')
        for pr in kids(lib,'property'):
            key=val(pr[1])
            if key=='Footprint':pr[2]=q(fp)
            elif key=='MPN':pr[2]=q(mpn)
            elif key=='Manufacturer':pr[2]=q('Specification only' if is_r else 'Vishay')
            elif key=='Datasheet':pr[2]=q('' if is_r else 'https://www.vishay.com/docs/45171/kseries.pdf')
            elif key=='LCSC Part':pr[2]=q('')
        c['search_query']=mpn
        c.pop('part_uuid',None)

# Add harness parts using simple, explicitly numbered native symbols, not fake catalog parts.
external=[]
def ext(ref,value,nets,kind='passive',mpn='',note='external harness / chassis mounted'):
    external.append(dict(designator=ref,value=value,nets=nets,kind=kind,mpn=mpn,note=note))
ext('SW1','RUN - SPST 30A DC',['BLOCKED12','MOTOR_BUS'])
ext('SW2','PRECHARGE - NO 2A DC',['BLOCKED12','PRE_R'])
ext('R8','10R 25W',['PRE_R','MOTOR_BUS'],mpn='RH02510R00FE02')
ext('C8','4700uF 35V',['MOTOR_BUS','GND'],mpn='EEUHD1V472',note='external electrolytic; pin 1 POSITIVE; check ripple capability')
ext('C9','4700uF 35V',['MOTOR_BUS','GND'],mpn='EEUHD1V472',note='external parallel capacitor; pin 1 POSITIVE')
ext('C10','4700uF 35V',['MOTOR_BUS','GND'],mpn='EEUHD1V472',note='external parallel capacitor; pin 1 POSITIVE')
ext('R9','3R 100W 1%',['MOTOR_BUS','DUMP_DRAIN'],mpn='RH1003R000FJ01')
ext('R10','3R 100W 1%',['MOTOR_BUS','DUMP_DRAIN'],mpn='RH1003R000FJ01')
ext('R11','1k 1W',['MOTOR_BUS','GND'],note='external discharge resistor, flameproof')
for i in range(4):
    ext('F'+str(i+1),'5A 32V DC fuse',['MOTOR_BUS',f'M{i}_PWR'],note='external inline automotive fuse and holder; provisional rating')
    c=next(c for c in intent if c['designator']=='J'+str(i+3))
    c['pins'][0]['signal_name']=f'M{i}_PWR'
# J7/J8 show physical terminals for the offboard bank; labels connect their harness parts.
# Smaller values improve drawing readability; connector function is documented in README.
for c in intent:
    if c['designator'].startswith('J'): c['value']='1714971'
# Re-layout cleanly on one A2 sheet. Every pin gets a short labeled wire or explicit NC.
out=['kicad_sch',['version',20260306],['generator',q('power-distro-finalize')],['uuid',q(uid('root'))],['paper',q('A2')],['title_block',['title',q('Power-distro: staged startup and regenerative clamp')],['date',q('2026-11-11')],['rev',q('A-prototype')],['comment',1,q('Circuit only - no routed PCB; chassis parts and harness included')]]]
used={val(one(refs[c['designator']],'lib_id')[1]) for c in intent}
liblist=['lib_symbols']+[copy.deepcopy(libs[n]) for n in sorted(used)]
# Generic harness symbol (pin 1 left, pin 2 right), visibly identified as OFFBOARD.
generic=parse('''(symbol "PowerDistro:Harness" (pin_names (offset 0)) (in_bom yes) (on_board no)
(property "Reference" "X" (at 0 5 0) (effects (font (size 1.27 1.27))))
(property "Value" "OFFBOARD" (at 0 -5 0) (effects (font (size 1.27 1.27))))
(symbol "Harness_0_1" (rectangle (start -6.35 2.54) (end 6.35 -2.54) (stroke (width 0.254) (type default)) (fill (type none))))
(symbol "Harness_1_1"
(pin passive line (at -10.16 0 0) (length 3.81) (name "1" (effects (font (size 1 1)))) (number "1" (effects (font (size 1 1)))))
(pin passive line (at 10.16 0 180) (length 3.81) (name "2" (effects (font (size 1 1)))) (number "2" (effects (font (size 1 1)))))))''')
liblist.append(generic)
for library,names in [('Device',['R','C_Polarized','Fuse']),('Switch',['SW_SPST','SW_Push'])]:
    standard=parse(Path('/usr/share/kicad/symbols/'+library+'.kicad_sym').read_text())
    for name in names:
        symbol=copy.deepcopy(next(z for z in kids(standard,'symbol') if val(z[1])==name))
        symbol[1]=q('PowerDistro:'+name)
        liblist.append(symbol)
out.append(liblist)
def text(s,x,y,size=1.6):out.append(['text',q(s),['at',x,y,0],['effects',['font',['size',size,size]],['justify','left']],['uuid',q(uid(s+str(x)))]] )
def place(ref,libid,value,nets,x,y,off=False,mpn=''):
    x=round(x/1.27)*1.27; y=round(y/1.27)*1.27
    lib=next(z for z in liblist[1:] if val(z[1])==libid)
    unitnums=sorted({int(val(s[1]).rsplit('_',2)[1]) for s in kids(lib,'symbol') if val(s[1]).rsplit('_',2)[1]!='0'}) or [1]
    for u in unitnums:
        yy=y+(u-1)*22.86
        inst=['symbol',['lib_id',q(libid)],['at',x,yy,0],['unit',u],['in_bom','yes'],['on_board','no' if off else 'yes'],['dnp','no'],['uuid',q(uid(ref+str(u)))],prop('Reference',ref,x-10.16,yy-10.16),prop('Value',value,x,yy+12.7)]
        for pr in kids(lib,'property'):
            k=val(pr[1])
            if k not in ['Reference','Value']:inst.append(prop(k,val(pr[2]),x,yy,True))
        if mpn:inst.append(prop('MPN',mpn,x,yy,True))
        inst.append(['instances',['project',q('power-distro'),['path',q('/'+uid('root')),['reference',q(ref)],['unit',u]]]])
        out.append(inst)
        for sub in kids(lib,'symbol'):
            su=int(val(sub[1]).rsplit('_',2)[1])
            if su not in [0,u]:continue
            for p in kids(sub,'pin'):
                pn=val(one(p,'number')[1]);at=one(p,'at'); px=x+float(at[1]);py=yy-float(at[2]);angle=float(at[3]);net=nets.get(pn)
                if net is None:
                    out.append(['no_connect',['at',px,py],['uuid',q(uid(ref+pn+'nc'))]]);continue
                dx,dy={0:(-5.08,0),180:(5.08,0),90:(0,5.08),270:(0,-5.08)}[angle]
                ex,ey=round(px+dx,4),round(py+dy,4)
                out.append(['wire',['pts',['xy',px,py],['xy',ex,ey]],['stroke',['width',0],['type','default']],['uuid',q(uid(ref+pn+'wire'))]])
                out.append(['label',q(net),['at',ex,ey,0],['effects',['font',['size',1,1]],['justify','left','bottom']],['uuid',q(uid(ref+pn+'label'))]])
positions={
'J1':(40,65),'D1':(115,65),'J2':(195,65),'SW1':(280,65),'SW2':(365,65),'R8':(465,65),
'J3':(40,125),'J4':(130,125),'J5':(220,125),'J6':(310,125),'J7':(400,125),'J8':(490,125),
'F1':(40,170),'F2':(130,170),'F3':(220,170),'F4':(310,170),'C8':(400,170),'R11':(490,170),
'U1':(40,235),'C1':(110,235),'C2':(180,235),'C3':(250,235),'C4':(320,235),'C5':(390,235),
'U2':(40,305),'U3':(120,305),'R1':(200,280),'R2':(200,330),'R3':(280,280),'R4':(280,330),'R5':(120,355),'C6':(40,380),
'U4':(365,305),'R6':(445,280),'R7':(445,330),'C7':(365,365),'Q1':(525,305),'D2':(525,350),
'C9':(270,375),'C10':(455,375),'R9':(460,220),'R10':(535,220)}
text('1. REGULATED 12V INPUT / REVERSE BLOCK / OFFBOARD RUN + PRECHARGE',20,27)
text('J2 harness: SW1 in parallel with SW2 + R8. Both OPEN = motor bus isolated from source.',20,36)
text('2. FOUR FUSED OUTPUTS + EXTERNAL CAPACITOR / RESISTOR TERMINALS',20,96)
text('3. BUS-POWERED CLAMP SUPPLY / EXTERNAL 200W RESISTOR BANK',20,198)
text('4. 13.5V HYSTERETIC COMPARATOR / GATE DRIVER / BRAKE MOSFET',20,260)
for c in intent:place(c['designator'],val(one(refs[c['designator']],'lib_id')[1]),c['value'],{str(p['pin_number']):p['signal_name'] for p in c['pins']},*positions[c['designator']])
for c in external:
    ref=c['designator']
    kind='SW_SPST' if ref=='SW1' else 'SW_Push' if ref=='SW2' else 'C_Polarized' if ref.startswith('C') else 'Fuse' if ref.startswith('F') else 'R'
    place(ref,'PowerDistro:'+kind,c['value'],{'1':c['nets'][0],'2':c['nets'][1]},*positions[ref],True,c['mpn'])
# Power flags document supply entering through passive connector/switch/diode.
flag=parse(Path('/usr/share/kicad/symbols/power.kicad_sym').read_text())
f=copy.deepcopy(next(x for x in kids(flag,'symbol') if val(x[1])=='PWR_FLAG'));f[1]=q('power:PWR_FLAG');liblist.append(f)
for i,net in enumerate(['VIN12','MOTOR_BUS','GND']):place('#FLG0'+str(i+1),'power:PWR_FLAG','PWR_FLAG',{'1':net},70+i*55,390)
text('Prototype: validate thresholds, inrush, resistor/diode/MOSFET temperature and regenerated energy before full load.',250,395,1.27)
(P/'motor-bus.kicad_sch').write_text('(\n'+ '\n'.join(dump(x) for x in out[1:])+'\n)\n' if False else dump(out)+'\n')
(P/'circuit-intent.json').write_text(json.dumps(intent,indent=2)+'\n')
(P/'harness-intent.json').write_text(json.dumps(external,indent=2)+'\n')
# Preserve normalized library to eliminate import-type mismatch warnings.
libout=['kicad_symbol_lib',['version',20241209],['generator',q('power-distro')]]
for l in liblist[1:]:
    if val(l[1]).startswith('kicad-copilot:'):
        c=copy.deepcopy(l);c[1]=q(val(c[1]).split(':',1)[1]);libout.append(c)
(P/'kicad-copilot.kicad_sym').write_text(dump(libout)+'\n')
custom=copy.deepcopy(generic);custom[1]=q('Harness')
customs=[]
for l in liblist[1:]:
    if val(l[1]).startswith('PowerDistro:'):
        l=copy.deepcopy(l);l[1]=q(val(l[1]).split(':',1)[1]);customs.append(l)
(P/'PowerDistro.kicad_sym').write_text(dump(['kicad_symbol_lib',['version',20241209],['generator',q('power-distro')],*customs])+'\n')
(P/'sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "kicad-copilot") (type "KiCad") (uri "${KIPRJMOD}/kicad-copilot.kicad_sym") (options "") (descr "")) (lib (name "PowerDistro") (type "KiCad") (uri "${KIPRJMOD}/PowerDistro.kicad_sym") (options "") (descr "Offboard harness")))\n')
# BOM from actual values/imported MPN fields, plus offboard inventory.
with (P/'motor-bus-bom.csv').open('w',newline='') as f:
    w=csv.writer(f);w.writerow(['Reference','Quantity','Value','Manufacturer_part','Location','Notes'])
    for c in intent:
        lib=libs[val(one(refs[c['designator']],'lib_id')[1])]
        mp=next((val(p[2]) for p in kids(lib,'property') if val(p[1])=='MPN'),'')
        w.writerow([c['designator'],1,c['value'],mp,'clamp/distribution assembly','Heatsink required' if c['designator'] in ['D1','Q1'] else ''])
    for c in external:w.writerow([c['designator'],1,c['value'],c['mpn'],'offboard',c['note']])
print('Wrote circuit, library, harness intent and BOM')
