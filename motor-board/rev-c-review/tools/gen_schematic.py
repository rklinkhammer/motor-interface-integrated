#!/usr/bin/env python3
"""Rev C review circuit. Generates functional hierarchical sheets and intent."""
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

# Probe headers replace all clip loops. Each signal is pin 1, GND pin 2.
probe_nets=['ITRIP','GND','VIN_RAW','BUS12','VM','DRV_3V3','SLEEP','DRVOFF',
            'PWM_DRV','DIR_DRV','NFAULT','IPROPI','PERMIT','Q1_B','Q1_C',
            'STOP_CHAIN','IPROPI_F','+5V','NFAULT_MON','ENC_3V3']
# One physical 2x20 debug header, odd pins signal and adjacent even pins GND.
for ref in list(parts):
    if ref.startswith('TP'):del parts[ref]
s.sym('Conn_2x20',5.08,25.4)
s.SYMS['Conn_2x20']=dict(ref='J',w=5.08,h=25.4,pins=s.box_pins(
    left=[(str(2*i+1),str(2*i+1),24.13-i*2.54,'passive') for i in range(20)],
    right=[(str(2*i+2),str(2*i+2),24.13-i*2.54,'passive') for i in range(20)]))
add('J7','Conn_2x20','DEBUG: odd SIGNAL / even GND',
    'Connector_PinHeader_2.54mm:PinHeader_2x20_P2.54mm_Vertical',
    {str(2*i+1+j):('GND' if j else net) for i,net in enumerate(probe_nets) for j in range(2)})

# Functional hierarchy; no duplicated components, global named inter-sheet nets.
groups['power'] = ['J1','R12','C1','C2','D1','U2','C8','C7','J6','JP8','JP9','TP3','TP4','TP18','TP20']
groups['carrier'] = ['U1','C3','C9','C10','D2','J2','R6','R14','R15','TP1','TP2','TP5','TP6','TP7','TP8','TP9','TP10','TP11','TP12']
groups['control'] = ['JP3','R1','R2','JP4','R3','R4','JP5','JP6','JP7','Q1','R7','R8','TP13','TP14','TP15','TP16']
groups['configuration'] = ['JP10','RV1','R13','JP11','R16','JP12','R17','JP13','R5','R18'] + ['JP%d'%i for i in range(16,21)] + ['R%d'%i for i in range(19,28)]
for name in groups:groups[name]=[ref for ref in groups[name] if not ref.startswith('TP')]
groups['interfaces'] = [ref for ref in parts if ref!='J7' and not any(ref in g for g in groups.values())]
groups['debug']=['J7']

notes={
 'debug':['J7 is a 2x20, 2.54mm header beside the H-bridge. Odd pin = signal, even pin = GND.',
          'Pins 3 and 4 are both GND. All even pins are GND. Do not install shunts on J7.',
          'Power and logic signals share this bank: use individual voltage-rated probe leads.',
          'This is NOT a Raspberry Pi, GPIO, or standard ribbon-cable interface.'],
 'power':['NORMAL: JP8/JP9 1-2. BENCH: 2-3; never bridge all three pins.',
          'R12 unchanged: Ohmite 13FR005E, 33.30mm measuring span; Kelvin sense.',
          'Bench input is regulated 3.3V only. Unplug controller harnesses for standalone operation.'],
 'carrier':['Pololu #5238 socketed, component side up. C9 directly across VM/GND.',
            'J7 debug bank: odd pins SIGNAL, adjacent even pins GND. See DEBUG sheet.',
            'J2 is removable motor-only plug. Encoder power/QA/QB remain on J5.',
            'D1/D2 DNP: clamp choice and pulse-energy qualification pending.'],
 'control':['JP3-7: pin 1 NORMAL, pin 2 COMMON, pin 3 BENCH; default 1-2.',
            'JP6 BENCH bypasses monitor and STOP. Prefer bench PERMIT through Q1.',
            'Open JP6 leaves DRVOFF pulled HIGH. STOP_CHAIN is NOT ground.'],
 'configuration':['JP16-20: 1-2 HIGH, 2-3 LOW, OPEN external drive at pin 2.',
                  'Bench defaults: EN LOW, PH LOW, SLEEP LOW, DRVOFF HIGH, PERMIT LOW.',
                  'JP10 CLOSED normal; OPEN floats ITRIP (~10A stock). Never short ITRIP to GND.',
                  'R13 6.8k + RV1 ~2k: measure 8-10k total; nominal ~4A band, validate chopping.',
                  'JP11/12/13 default 1-2. Relatch MODE/SR/DIAG by sleep/wake.',
                  'DIAG open selects carrier default including powered-off braking; not normal.'],
 'interfaces':['JP14/15 CLOSED normal. Open nFAULT link can falsely look healthy to monitor.',
               'U3 upright in socket; remove module shunt and I2C pullups; verify module pinout.',
               'Monitor 3V3 and FPGA 3V3 stay separate. Encoder calibration: 249 counts/output rev.',
               'Unused buffer inputs grounded; spare headers removed. J3/J4 pin orders retained.']}

def main():
    serial=itertools.count()
    s.u=lambda: str(uuid.uuid5(uuid.UUID(ROOT),"revc-item-%d"%next(serial)))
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
        s.TEXTS=[(name.upper()+' - REV C REVIEW',25,20)]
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
       (title_block (title "DMOTOR REV C - SERVICE / BENCH REVIEW") (date "2026-12-06") (rev "C REVIEW"))
       (lib_symbols)
       (text "Review only - not fabrication qualified. See README.md for defaults and validation." (at 25 25 0)
         (effects (font (size 1.5 1.5)) (justify left)) (uuid "{s.u()}"))
       {''.join(root_items)} (sheet_instances (path "/" (page "1"))))'''
    (OUT/'motor-board.kicad_sch').write_text(root)
    (OUT/'circuit-intent.json').write_text(json.dumps(all_intent,indent=2,sort_keys=True)+'\n')
    (OUT/'component-groups.json').write_text(json.dumps(groups,indent=2)+'\n')
    print('Rev C:',len(parts),'components,',len(groups),'functional sheets')

if __name__=='__main__': main()
