#!/usr/bin/env python3
"""Generate a hole-addressed comparator breadboard plan and check it against KiCad XML.
Power stage is deliberately wired/soldered off the solderless board.
"""
from pathlib import Path
import csv,json,html,subprocess,hashlib,xml.etree.ElementTree as ET
P=Path(__file__).resolve().parents[1]; O=P/'breadboard';O.mkdir(exist_ok=True)
pins={
'U2.1':'e18','U2.2':'e19','U2.3':'e20','U2.4':'e21',
'U2.5':'f21','U2.6':'f20','U2.7':'f19','U2.8':'f18',
'U3.1':'e8','U3.2':'e9','U3.3':'e10',
'R1.1':'a15','R1.2':'a20','R2.1':'b20','R2.2':'b25',
'R3.1':'c18','R3.2':'c12','R4.1':'b14','R4.2':'b18',
'R5.1':'b4','R5.2':'b8','C6.1':'g18','C6.2':'g21'}
wires=[
('W01','b1','f1','5V bridge'),('W02','h1','h18','5V to U2.8'),
('W03','i1','a4','5V to R5'),('W04','j1','a14','5V to R4'),
('W05','d30','f30','GND bridge'),('W06','a30','a9','GND to U3.2'),
('W07','b30','b21','GND to U2.4'),('W08','g30','h21','GND to unused U2.5 / C6'),
('W09','h30','a25','GND to R2'),('W10','d8','d10','U3 REF to cathode'),
('W11','a8','d19','VREF to U2.2'),('W12','c8','h20','VREF to unused U2.6'),
('W13','b12','c20','R3 feedback to SENSE')]
ports=[('P1','a1','+5V_CLAMP','From external U1.3'),('P2','c30','GND','Kelvin return to Q1 source/control ground'),('P3','b15','MOTOR_BUS','Sense lead only; from downstream bus'),('P4','d18','CLAMP_CMD','To external TC4420 U4.2')]
# All five holes of a row-side connect; center trench and different rows do not.
def node(h):return ('L' if h[0]<='e' else 'R')+h[1:]
parent={}
def find(a):
 parent.setdefault(a,a)
 if parent[a]!=a:parent[a]=find(parent[a])
 return parent[a]
def join(a,b):parent[find(node(a))]=find(node(b))
occupied={}
for name,h in pins.items():
 assert h not in occupied,(h,name,occupied.get(h));occupied[h]=name
for name,a,b,_ in wires:
 for h in [a,b]:
  assert h not in occupied,(h,name,occupied.get(h));occupied[h]=name
 join(a,b)
for name,h,_,_ in ports:
 assert h not in occupied,(h,name);occupied[h]=name
subprocess.run(['kicad-cli','sch','export','netlist','--format','kicadxml','-o',str(O/'netlist.xml'),str(P/'power-distro.kicad_sch')],check=True)
netlist=ET.parse(O/'netlist.xml').getroot()
net_of={x.get('ref')+'.'+x.get('pin'):n.get('name').rsplit('/',1)[-1] for n in netlist.find('nets') for x in n}
realized={}
for pin,h in pins.items():realized.setdefault(find(node(h)),set()).add(net_of[pin])
for _,h,net,_ in ports:realized.setdefault(find(node(h)),set()).add(net)
assert all(len(v)==1 for v in realized.values()),realized
# Every expected equal-net pair must be electrically joined, including connector leads.
endpoints=[(pin,h,net_of[pin]) for pin,h in pins.items()]+[(n,h,net) for n,h,net,_ in ports]
for _,h,net in endpoints:
 for _,hh,nn in endpoints:
  if net==nn:assert find(node(h))==find(node(hh)),(net,h,hh)
assert find(node('f19')) not in [find(node(h)) for pin,h in pins.items() if pin!='U2.7']
with (O/'placement.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['Pin','Hole','Schematic net']);w.writerows((pin,h,net_of[pin]) for pin,h in pins.items())
with (O/'jumpers.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['ID','From','To','Function']);w.writerows(wires)
(O/'validation.json').write_text(json.dumps({'result':'PASS','schematic_sha256':hashlib.sha256((P/'power-distro.kicad_sch').read_bytes()).hexdigest(),'checks':['one lead per hole','five-hole strip connectivity','no shorts between schematic nets','every intended common net joined','unused U2.7 isolated'],'pin_count':len(pins),'jumper_count':len(wires),'scope':'Only solderless comparator/reference section; offboard construction requires physical verification'},indent=2)+'\n')
# SVG: drawn directly from checked hole data; not an AI rendering.
S=[]
def el(s):S.append(s)
def tx(x,y,t,size=18,fill='#24354b',anchor='start'):
 el(f'<text x="{x}" y="{y}" font-family="DejaVu Sans,sans-serif" font-size="{size}" fill="{fill}" text-anchor="{anchor}">{html.escape(str(t))}</text>')
def line(x1,y1,x2,y2,color='#6b7e91',width=2):el(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{width}"/>')
def rect(x,y,w,h,fill,stroke='none',radius=6):el(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{fill}" stroke="{stroke}"/>')
def xy(h):
 c='abcdefghij'.index(h[0]);return 140+c*24+(30 if c>=5 else 0),170+(int(h[1:])-1)*29
el('<svg xmlns="http://www.w3.org/2000/svg" width="1500" height="1280" viewBox="0 0 1500 1280">')
rect(0,0,1500,1280,'#f3f6fa');tx(45,49,'POWER-DISTRO • SOLDERLESS CONTROL LAYOUT',29)
tx(45,82,'Top view • first 30 rows of a standard 830-point breadboard • IC notch faces row 1',18)
rect(45,104,1410,37,'#fff0d9');tx(60,129,'Only U2, U3, R1–R5 and C6 here. Gate driver and every power-current path stay off this board.',18,'#7d3c00')
rect(90,149,342,900,'#ffffff','#c8d1dc');rect(243,151,25,895,'#f3f6fa')
for col in 'abcdefghij':tx(xy(col+'1')[0],161,col,14,anchor='middle')
for r in range(1,31):
 tx(112,xy('a'+str(r))[1]+5,r,13,anchor='end')
 for side in ['abcde','fghij']:
  line(*xy(side[0]+str(r)),*xy(side[-1]+str(r)),'#e1e5ea',7)
 for col in 'abcdefghij':
  x,y=xy(col+str(r));el(f'<circle cx="{x}" cy="{y}" r="3.5" fill="#677483"/>')
# jumper routes: thin colored lines; dots only at actual endpoints, crossings not connections.
for idx,(name,a,b,desc) in enumerate(wires):
 color='#d24b47' if idx<4 else '#536273' if idx<9 else '#784ab8'
 x,y=xy(a);xx,yy=xy(b)
 # route long wires outside the board on separate lanes
 if abs(y-yy)>150:
  lane=60-(idx%5)*8 if a[0]<='e' else 450+(idx%5)*9
  el(f'<path d="M{x} {y} H{lane} V{yy} H{xx}" fill="none" stroke="{color}" stroke-width="2"/>')
 else:line(x,y,xx,yy,color,2)
 for ex,ey in [(x,y),(xx,yy)]:el(f'<circle cx="{ex}" cy="{ey}" r="4" fill="{color}"/>')
# DIP body and pins
x,y=xy('e18');xx,_=xy('f18');rect(x-2,y-12,xx-x+4,111,'#233547')
el(f'<path d="M{x+16} {y-12} a10 10 0 0 0 20 0" fill="#f3f6fa"/>')
for pin in range(1,9):
 h=pins['U2.'+str(pin)];px,py=xy(h);tx(px+(-10 if pin<=4 else 10),py+5,pin,12,'#1b2838', 'end' if pin<=4 else 'start')
tx((x+xx)/2,y+37,'U2',16,'white','middle');tx((x+xx)/2,y+60,'393',14,'white','middle')
# reference shown as pin-number adapter to avoid false TO92 orientation
for pin in [1,2,3]:
 x,y=xy(pins['U3.'+str(pin)]);rect(x-7,y-7,14,14,'#d7b75a');tx(x+22,y+5,'U3.'+str(pin),13)
# parts
for ref,label,color in [('R1','43.2k','#dbb273'),('R2','10k','#dbb273'),('R3','432k','#dbb273'),('R4','4.7k','#dbb273'),('R5','1k','#dbb273'),('C6','100nF','#5085bf')]:
 x,y=xy(pins[ref+'.1']);xx,yy=xy(pins[ref+'.2']);line(x,y,xx,yy,'#9d752f' if ref[0]=='R' else '#38699c',4)
 mx,my=(x+xx)/2,(y+yy)/2;rect(mx-7,my-14,14,28,color,'#635341',2)
 tx(mx+15 if ref=='C6' else mx-12,my,ref,12,'#253249','start' if ref=='C6' else 'end')
for n,h,net,_ in ports:
 x,y=xy(h);el(f'<circle cx="{x}" cy="{y}" r="7" fill="none" stroke="#0c8490" stroke-width="3"/>')
 tx(x-12,y-7,n,12,'#006f78','end')
# right-side construction tables
rx=525
tx(rx,177,'1  COMPONENT PLACEMENT',22)
rows=[('U2 LM393P','e18–e21 / f18–f21; notch UP'),('U3 TL431BCLP','pin 1 → e8; pin 2 → e9; pin 3 → e10'),('R1 43.2k 1%','a15 ↔ a20'),('R2 10k 1%','b20 ↔ b25'),('R3 432k 1%','c18 ↔ c12'),('R4 4.7k 1%','b14 ↔ b18'),('R5 1k 1%','b4 ↔ b8'),('C6 100nF ceramic','g18 ↔ g21 (non-polarized)')]
for i,(a,b) in enumerate(rows):
 yy=210+i*29;tx(rx,yy,a,16);tx(rx+260,yy,b,16)
tx(rx,470,'2  JUMPERS — one wire per listed pair',22)
for i,(n,a,b,desc) in enumerate(wires):
 yy=505+i*27;tx(rx,yy,f'{n}   {a} ↔ {b}',16);tx(rx+240,yy,desc,16)
tx(rx,897,'3  FOUR OFFBOARD CONNECTIONS',22)
for i,(n,h,net,desc) in enumerate(ports):
 yy=931+i*31;tx(rx,yy,f'{n}  {h}  {net}',16);tx(rx+265,yy,desc,15)
tx(60,1096,'READ BEFORE INSERTING PARTS',22)
for i,t in enumerate(['Each a–e row is one strip; each f–j row is a separate strip. The center trench is NOT connected.',
'The long side power rails are unused. Confirm strip connectivity with a meter; no assumption about rail splits.',
'Use the axial/radial through-hole parts in the current BOM. Keep resistance values and 1% tolerance.',
'U3: use a labeled TO-92 adapter or carefully formed insulated leads. Match numbered pins, not this drawing’s silhouette.',
'Crossing jumper lines are insulated wires, NOT junctions. CSV hole tables are authoritative. U2 pin 7 (f19) stays NC.']):tx(60,1130+i*26,t,17)
el('</svg>');(O/'control-layout.svg').write_text('\n'.join(S))
print('PASS: breadboard hole occupancy/connectivity matches exported KiCad circuit')
# Offboard wiring list is exported directly from schematic net membership.
control_refs={'U2','U3','R1','R2','R3','R4','R5','C6'}
with (O/'offboard-connections.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['Net','Offboard component pins','Breadboard boundary'])
 for n in netlist.find('nets'):
  nn=n.get('name').rsplit('/',1)[-1]; ps=[x.get('ref')+'.'+x.get('pin') for x in n if x.get('ref') not in control_refs]
  if ps:w.writerow([nn,'; '.join(ps),'; '.join(f'{p} at {h}' for p,h,net,_ in ports if net==nn)])
# Physical arrangement + explicit circuit routes. This is not a scale PCB drawing.
S=[];el('<svg xmlns="http://www.w3.org/2000/svg" width="1500" height="1280" viewBox="0 0 1500 1280">')
rect(0,0,1500,1280,'#f3f6fa');tx(40,48,'MOTOR-BUS DETAIL • WIRED POWER ASSEMBLY',29)
tx(40,80,'Mount on an insulated base; resistors and semiconductors on suitable heatsinks. Not to scale.',18)
rect(40,100,1420,43,'#fff0d9');tx(55,128,'Heavy paths use soldered/crimped wire or busbars. Solderless breadboard carries comparator/reference signals only.',17,'#7d3c00')
def box(x,y,w,h,title,sub,fill='#e2ebf5'):
 rect(x,y,w,h,fill,'#8da4bb');tx(x+12,y+25,title,19)
 for i,t in enumerate(sub):tx(x+12,y+51+i*23,t,16)
box(40,175,230,108,'J1: regulated input',['1 = +12V (fused)','2 = GND'])
box(310,175,230,108,'D1 + heatsink',['Pins 1 + 3: VIN12','Pin 2 / tab: BLOCKED12'])
box(580,175,360,108,'J2: switch harness',['1 = BLOCKED12; 2 = MOTOR_BUS','SW1 RUN || (SW2 PRE + R8 10Ω)'])
box(990,175,465,108,'MOTOR_BUS distribution',['Downstream of SW1/SW2','All motor-board branches and clamp stay here'])
for x1,x2 in [(270,310),(540,580),(940,990)]:line(x1,225,x2,225,'#c7403c',6)
line(1220,283,1220,315,'#c7403c',6);line(180,315,1390,315,'#c7403c',6)
tx(50,309,'MOTOR_BUS',17,'#a92827')
box(40,365,300,145,'J3–J6: motor outputs',['MOTOR_BUS → F1–F4 → pin 1','Pin 2 = power GND return','No per-motor switches','5A fuses: provisional'], '#e4eef9')
box(390,365,300,145,'J7: capacitor bank',['1 = C8/C9/C10 positive','2 = all capacitor negatives','3 × 4700µF / 35V in parallel','R11 1kΩ / 1W across bus'], '#e7f0e9')
box(740,365,330,145,'J8: braking resistors',['Pin 1 → R9 || R10 → pin 2','2 × 3Ω / 100W on heatsink','Pin 2 = DUMP_DRAIN, not GND','Use short, paired leads'], '#f7e7d6')
box(1120,365,335,145,'Clamp power + drive island',['Soldered U1 / U4 / Q1 assembly','Adjacent to C8–C10 and J8','D2 directly at drain / bus','Details below'], '#e7e5f3')
for x in [180,540,905,1280]:line(x,315,x,365,'#c7403c',5)
line(1070,450,1100,450,'#aa741b',5);line(1100,450,1100,490,'#aa741b',5);line(1100,490,1120,490,'#aa741b',5)
line(80,555,1400,555,'#394b5e',6);tx(50,583,'POWER GND: separate heavy returns to source negative; control ground joins at Q1 source / capacitor negative.',17)
for x in [180,540,1280]:line(x,510,x,555,'#394b5e',5)
box(40,625,650,265,'SOLDERED CONTROL / GATE ISLAND',['U1 L7805: 1 = MOTOR_BUS; 2 = GND; 3 = +5V_CLAMP','C1 1µF: U1.1 → GND; C2 1µF: U1.3 → GND','U4 TC4420: pins 1 + 8 = +5V; pins 4 + 5 = GND','U4 pin 2 = P4 CLAMP_CMD; pin 3 = NC','U4 pins 6 + 7 → R6 10Ω → Q1 pin 1 (gate)','R7 10kΩ: directly from Q1 gate to Q1 pin 3 (source)','C3/C4 1µF + C5 100µF + C7 100nF: across U4 supply','C5 positive to +5V. Place decouplers at U4 pins.'])
box(730,625,725,265,'MOSFET / DIODE PIN MAP',['Q1 IRLZ44NPBF: 1 gate; 2 drain/tab; 3 source','Q1.2 → J8.2 DUMP_DRAIN; Q1.3 → POWER GND','D2 STPS30100ST: pins 1 + 3 → DUMP_DRAIN','D2 pin 2 / tab → MOTOR_BUS (flyback diode)','D1 has the same A–K–A pin numbering, different nets!','TO-220 pins: numbered face toward you, leads down, 1–2–3','D1 tab, D2 tab and Q1 tab are DIFFERENT live nets.','Use separate heatsinks or electrically insulating mounts.'])
box(40,925,650,190,'BREADBOARD BOUNDARY (four low-current leads)',['P1 a1  ← +5V_CLAMP from U1.3','P2 c30 ← Kelvin GND at Q1 source / control return','P3 b15 ← MOTOR_BUS sense lead downstream of SW1','P4 d18 → TC4420 input U4.2','Keep gate drive + return short; no gate cable to breadboard.'], '#e7f0e9')
box(730,925,725,190,'STAGED STARTUP',['1. SW1 open; SW2 released; motors inhibited. Logic on first.','2. Hold SW2 ≥2s; check bus within 1V of BLOCKED12.','3. Close SW1, then release SW2. Start motors individually.','4. To stop: inhibit/coast; stop wheels, then open SW1.','5. Keep clamp attached; wait ≥60s and measure before handling.'], '#fff0d9')
tx(40,1164,'Layout is electrically cross-checked, not hardware-qualified. First test the control circuit with a current-limited source.',18)
tx(40,1195,'Transfer the comparator section to soldered perfboard before relying on it during loaded motor tests.',18)
tx(40,1226,'See BUILD.md, placement.csv, jumpers.csv and offboard-connections.csv for assembly and continuity checks.',18)
el('</svg>');(O/'power-assembly.svg').write_text('\n'.join(S))
