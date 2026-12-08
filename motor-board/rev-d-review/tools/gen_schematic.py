#!/usr/bin/env python3
"""Rev D review circuit. Generates functional hierarchical sheets and intent."""
import copy
import itertools
import json
import re
from pathlib import Path
import uuid
import schematic_base as s

OUT = Path(__file__).resolve().parents[1]
ROOT = s.ROOT_UUID
H = 'Connector_PinHeader_2.54mm:PinHeader_1x%02d_P2.54mm_Vertical'
R = s.FP['R']
C = s.FP['C']
parts = {c[0]: list(copy.deepcopy(c)) for c in s.COMPONENTS}
groups = {}

def change(ref, nets=None, value=None, fp=None):
    if nets: parts[ref][7].update(nets)
    if value: parts[ref][2] = value
    if fp: parts[ref][3] = fp

def add(ref, symbol, value, fp, nets, dnp=False):
    parts[ref] = [ref, symbol, value, fp, 0, 0, dnp, nets]

def header(ref, value, nets):
    add(ref, 'Conn_1x%02d' % len(nets), value, H % len(nets),
        {str(i+1): n for i,n in enumerate(nets)})

def resistor(ref, value, a, b):
    add(ref, 'R', value, R, {'1': a, '2': b})

# Rail names distinguish controller sources from selected local supplies.
change('J1', fp='TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal')
parts['J2'][1] = 'Conn_1x02'
parts['J2'][7] = {'1':'OUT1', '2':'OUT2'}
change('J2', value='M0 M1: unplug with drive OFF', fp='Connector_Phoenix_MSTB:PhoenixContact_MSTBA_2,5_2-G-5,08_1x02_P5.08mm_Horizontal')
add('J5','Conn_1x04','ENC: 5V GND QA QB',
    'TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-4-5.08_1x04_P5.08mm_Horizontal',
    {'1':'+5V','2':'GND','3':'QA_5','4':'QB_5'})
header('J6','BENCH: regulated 3V3 / GND',['BENCH_3V3','GND'])
change('U1',{'VM':'VM','VDD':'DRV_3V3','SLEEP':'SLEEP','MODE':'MODE','SR':'SR'})
change('C7',fp='Capacitor_THT:CP_Radial_D5.0mm_P2.50mm')
change('C3',{'1':'DRV_3V3'})
change('U4',{'1':'ENC_3V3'})
# Unused buffer channels have deterministic inputs without assembly shunts.
del parts['JP1']; del parts['JP2']
change('U4',{'7':'GND','9':'GND','11':'GND','14':'GND',
             '6':('NC',),'10':('NC',),'12':('NC',),'15':('NC',)})
change('C5',{'1':'ENC_3V3'})
change('U3',fp='Review:INA226_VerticalSocket')
change('Q1',{'3':'Q1_C'},fp='Package_TO_SOT_THT:TO-92_Inline_Wide')
change('R1',{'1':'EN_SRC'})
change('R3',{'1':'PH_SRC'})
change('R7',{'1':'PERMIT_SRC'})
change('R5',{'1':'DIAG_NORMAL'})
change('R10',{'1':'IPROPI_LINK'})
change('R9',{'2':'NFAULT_MON'})
change('J4',{'6':'NFAULT_MON'})
change('RV1',{'1':'ITRIP_R'},value='100k trim to ~2k; total ~9k')
change('R13',value='6.8k 1% FITTED')
add('C9','CP','470u 35V VM bulk','Capacitor_THT:CP_Radial_D10.0mm_P5.00mm',{'1':'VM','2':'GND'})
add('C10','C','100n 50V',C,{'1':'VM','2':'GND'})
# D1 remains upstream; separate VM clamp provision, never silently populated.
parts['D1'][6] = True
add('D2','D','DNP: VM TVS select after transient test',
    'Diode_THT:D_DO-15_P10.16mm_Horizontal',{'1':'VM','2':'GND'},True)

# Pins 1-2 NORMAL, 2-3 BENCH. Single shunt per selector.
for ref,name,a,b,c in [
 ('JP3','EN / IN1','PWM','EN_SRC','BENCH_EN'),
 ('JP4','PH / IN2','DIR','PH_SRC','BENCH_PH'),
 ('JP5','SLEEP','DRV_3V3','SLEEP_SRC','BENCH_SLEEP'),
 ('JP6','DRVOFF','Q1_C','DRVOFF','BENCH_DRVOFF'),
 ('JP7','PERMIT','PERMIT','PERMIT_SRC','BENCH_PERMIT'),
 ('JP8','VDD','+3V3','DRV_3V3','BENCH_3V3'),
 ('JP9','ENC VDD','FPGA_3V3','ENC_3V3','BENCH_3V3')]:
    header(ref,name+': 1-2 NORMAL / 2-3 BENCH',[a,b,c])
header('JP10','ITRIP: CLOSED SET / OPEN FLOAT ~10A',['ITRIP','ITRIP_R'])
header('JP11','MODE: 1-2 PH/EN / OPEN IN-IN / 2-3 IND',['GND','MODE','MODE_IND'])
header('JP12','SR: 1-2 FAST / 2-3 MED / OPEN SLOW',['GND','SR','SR_MED'])
header('JP13','DIAG: 1-2 NORMAL / 2-3 OFFSTATE',['DIAG_NORMAL','DIAG_SET','DIAG_TEST'])
header('JP14','nFAULT isolation: CLOSED',['NFAULT','NFAULT_MON'])
header('JP15','IPROPI isolation: CLOSED',['IPROPI','IPROPI_LINK'])
resistor('R14','100k','SLEEP','GND')
resistor('R15','1k','SLEEP_SRC','SLEEP')
resistor('R16','16k 1%','MODE_IND','GND')
resistor('R17','16k 1%','SR_MED','GND')
resistor('R18','48k 1%','DIAG_TEST','GND')
for i,name in enumerate(['EN','PH','SLEEP','DRVOFF','PERMIT']):
    resistor('R%d'%(19+i),'1k','BENCH_3V3','BENCH_'+name+'_HI')
    header('JP%d'%(16+i),name+': 1-2 HIGH / 2-3 LOW / OPEN EXT',
           ['BENCH_'+name+'_HI','BENCH_'+name,'GND'])
# Bench signals remain bounded when level shunts / generator leads are absent.
for i,name in enumerate(['EN','PH','SLEEP','PERMIT']):
    resistor('R%d'%(24+i),'100k','BENCH_'+name,'GND')

# Simplified production-facing circuit. Bench level controls live off-board.
for ref in ['C10','D1','D2','JP12','JP13','R16','R17','R18'] + ['JP%d'%i for i in range(16,21)] + ['R%d'%i for i in range(19,24)]:
    del parts[ref]
change('U1',{'SR':'GND'})
change('R5',{'1':'DIAG_SET'})
header('JP6','DRVOFF: CLOSED NORMAL / OPEN ISOLATE; bench at pin2',['Q1_C','DRVOFF'])
header('JP11','MODE: CLOSED PH/EN / OPEN IN-IN',['GND','MODE'])
change('C9',value='470u 35V ON CARRIER; horizontal 10x16 max')
for ref in list(parts):
    if ref.startswith('TP'):del parts[ref]
probe_nets=['PWM_DRV','DIR_DRV','SLEEP','DRVOFF','NFAULT','IPROPI']
s.sym('Conn_2x06',5.08,10.16)
s.SYMS['Conn_2x06']=dict(ref='J',w=5.08,h=10.16,pins=s.box_pins(
 left=[(str(2*i+1),str(2*i+1),6.35-i*2.54,'passive') for i in range(6)],
 right=[(str(2*i+2),str(2*i+2),6.35-i*2.54,'passive') for i in range(6)]))
add('J7','Conn_2x06','DRIVER PROBES: odd SIGNAL / even GND',
 'Connector_PinHeader_2.54mm:PinHeader_2x06_P2.54mm_Vertical',
 {str(2*i+1+j):('GND' if j else net) for i,net in enumerate(probe_nets) for j in range(2)})
header('J8','POWER PROBES: VIN VM VDD GND',['BUS12','VM','DRV_3V3','GND'])
header('J9','STOP RETURN / GND: NO SHUNT',['STOP_CHAIN','GND'])
# Sense input stays upstream until the actual INA226 module VBUS wiring is verified.
groups['power']=['J1','R12','C1','C2','U2','C8','C7','J6','JP8','JP9']
groups['carrier']=['U1','C3','C9','J2','R6','R14','R15']
groups['control']=['JP3','R1','R2','JP4','R3','R4','JP5','JP6','JP7','Q1','R7','R8','R24','R25','R26','R27']
groups['configuration']=['JP10','RV1','R13','JP11','R5']
groups['interfaces']=[r for r in parts if r not in ('J7','J8','J9') and not any(r in g for g in groups.values())]
groups['debug']=['J7','J8','J9']
notes={
 'power':['JP8/9: 1-2 NORMAL, 2-3 BENCH. J6 regulated 3.3V only.',
          'R12 unchanged 33.30mm measuring span; located in the short input power path.',
          'No populated TVS protection is claimed. Transient protection remains unqualified.'],
 'carrier':['C9 mounts ON the removable Pololu carrier VM/GND capacitor holes, not motherboard.',
            '470u/35V provisional: horizontal 10mm diameter x16mm body max; verify leads/ESR/ripple.',
            'C9 projects beyond carrier end as Pololu photo 0J13956; short bent leads + support.',
            'J2 disconnects motor only; encoder stays on J5. Unplug only with drive inhibited.'],
 'control':['JP3/4/5/7: 1 NORMAL / 2 COMMON / 3 BENCH. JP6 two-pin isolation CLOSED.',
            'Bench levels/PWM come from removable adapter or generator; see BENCH-ADAPTER.txt.',
            'Open JP6 leaves DRVOFF HIGH. External drive at JP6.2 bypasses monitor AND STOP.',
            'Prefer JP7 BENCH through Q1, retaining the external STOP return.'],
 'configuration':['JP10 CLOSED=SET; OPEN=FLOAT (~10A stock). Do not ground ITRIP.',
                  'R13=6.8k, RV1~2k; 8-10k total selects nominal 4A band. Verify chopping.',
                  'JP11 CLOSED=PH/EN; OPEN=IN/IN. Relatch by sleep/wake.',
                  'SR fixed FAST; DIAG fixed 9.1k normal latched-fault setting.'],
 'interfaces':['JP14/15 CLOSED normal. Open fault link can appear healthy at monitor.',
               'U3 vertical socket: remove module shunt and I2C pullups; verify physical pinout.',
               'INA226 VBUS remains upstream of carrier protection; does not supervise VM.',
               'J3/J4 pinout and coordinates unchanged. Encoder 249 counts/output revolution.'],
 'debug':['J7: 1 EN, 3 PH, 5 SLEEP, 7 DRVOFF, 9 nFAULT, 11 IPROPI. Even pins GND.',
          'J8: 1 VIN, 2 VM, 3 VDD, 4 GND. J9: 1 STOP return, 2 GND. NO SHUNTS.',
          'ITRIP at JP10. PERMIT at JP7. Q1 collector at JP6 pin1; source selectors 2=common.',
          'Use exposed male probe tails on selector headers; installed sockets hide contacts.']}

def main():
    serial=itertools.count()
    s.u=lambda: str(uuid.uuid5(uuid.UUID(ROOT),"revd-item-%d"%next(serial)))
    all_intent={}
    root_items=[]
    flagged=set()
    original_power=set(s.POWER_NETS)
    # Custom power symbols for selected rails, with flags explicitly scoped to each sheet.
    for net in ['DRV_3V3','ENC_3V3','BENCH_3V3','VM']:
        s.SYMS[net]=dict(ref='#PWR',power=True,w=0,h=0,pins=[('1',net,0,0,270,'power_in')])
        s.POWER_NETS.add(net)
    for page,(name,refs) in enumerate(groups.items(),2):
        sheet_id=str(uuid.uuid5(uuid.UUID(ROOT),name))
        sheet_root=str(uuid.uuid5(uuid.UUID(ROOT),name+'file'))
        selected=[]
        # 4 columns of roomy cells; carrier gets a dedicated tall first row.
        for i,ref in enumerate(refs):
            c=copy.deepcopy(parts[ref])
            col,row=i%4,i//4
            c[4],c[5]=65+col*100,65+row*42
            if ref=='J7':c[4],c[5]=100,90
            selected.append(c)
        s.COMPONENTS=selected
        s.ROOT_UUID=sheet_root
        s.TEXTS=[(name.upper()+' - REV D REVIEW',25,20)]
        sy=65+((len(refs)+3)//4)*42
        if name=='debug':sy=145
        for i,n in enumerate(notes[name]): s.TEXTS.append((n,25,sy+i*7))
        # Each sheet's referenced power nets need a valid explicit source for ERC.
        used={n for c in selected for n in c[7].values() if isinstance(n,str)}
        flags=(used & s.POWER_NETS)-{'+5V'}-flagged
        flagged.update(flags)
        s.FLAG_STATIONS={n:(35+i*45,sy+len(notes[name])*7+20) for i,n in enumerate(sorted(flags))}
        s.main()
        sch=(OUT/'motor-board.kicad_sch').read_text()
        if name!='configuration':sch=sch.replace('(paper "A2")','(paper "'+('A4' if name=='debug' else 'A3')+'")')
        sch=re.sub(r'#(PWR|FLG)(\d+)',lambda m:'#'+m[1]+str(page)+m[2],sch)
        # A2 fits the functional sheets with 42mm row pitch.
        sch=sch.replace(f'(path "/{sheet_root}"',f'(path "/{ROOT}/{sheet_id}"')
        sch=sch.replace('(sheet_instances (path "/" (page "1")))','')
        (OUT/(name+'.kicad_sch')).write_text(sch)
        all_intent.update(json.loads((OUT/'circuit-intent.json').read_text()))
        x,y=25+(page-2)%2*130,50+(page-2)//2*65
        root_items.append(f'''(sheet (at {x} {y}) (size 105 40) (fields_autoplaced yes)
          (stroke (width 0.1524) (type default)) (fill (color 0 0 0 0)) (uuid "{sheet_id}")
          (property "Sheetname" "{name.upper()}" (at {x} {y-2} 0) (effects (font (size 2 2)) (justify left bottom)))
          (property "Sheetfile" "{name}.kicad_sch" (at {x} {y+42} 0) (effects (font (size 1.27 1.27)) (justify left top)))
          (instances (project "motor-board" (path "/{ROOT}" (page "{page}")))))''')
    root=f'''(kicad_sch (version 20260306) (generator "eeschema") (generator_version "10.0")
       (uuid "{ROOT}") (paper "A3")
       (title_block (title "DMOTOR REV D - SERVICE / BENCH REVIEW") (date "2026-12-06") (rev "D REVIEW"))
       (lib_symbols)
       (text "Review only - not fabrication qualified. See README.md for defaults and validation." (at 25 25 0)
         (effects (font (size 1.5 1.5)) (justify left)) (uuid "{s.u()}"))
       {''.join(root_items)} (sheet_instances (path "/" (page "1"))))'''
    (OUT/'motor-board.kicad_sch').write_text(root)
    (OUT/'circuit-intent.json').write_text(json.dumps(all_intent,indent=2,sort_keys=True)+'\n')
    (OUT/'component-groups.json').write_text(json.dumps(groups,indent=2)+'\n')
    print('Rev D:',len(parts),'components,',len(groups),'functional sheets')

if __name__=='__main__': main()
