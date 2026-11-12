#!/usr/bin/env python3
"""Rev B complete LiPo-to-board wiring; build the existing motor bus as child sheet.
Module pins are named harness contacts, not guessed vendor converter pin numbers.
"""
import importlib.util,copy,json,csv
from pathlib import Path
P=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('clamp',P/'tools/finalize.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
parse,dump,q,kids,one,val=m.parse,m.dump,m.q,m.kids,m.one,m.val
old_uid=m.uid;rootid=old_uid('system-root');sheetid=old_uid('motor-bus-sheet')
boundary={'VIN12','GND','M0_PWR','M1_PWR','M2_PWR','M3_PWR'}
child=parse((P/'motor-bus.kicad_sch').read_text())
for obj in child:
 if not isinstance(obj,list):continue
 if obj[0]=='label' and val(obj[1]) in boundary:
  obj[0]='global_label';obj.insert(2,['shape','bidirectional'])
 if obj[0]=='symbol':
  inst=one(obj,'instances')
  if inst:
   for pr in kids(inst,'project'):
    for path in kids(pr,'path'):path[1]=q('/'+rootid+'/'+sheetid)
(P/'motor-bus.kicad_sch').write_text(dump(child)+'\n')
# Build root with standard THT/wired parts and existing-board interface symbols.
m.uid=lambda s:rootid if s=='root' else old_uid('system/'+s)
m.out=['kicad_sch',['version',20260306],['generator',q('power-distro-system')],['uuid',q(rootid)],['paper',q('A2')],['title_block',['title',q('4S LiPo to Zybo, monitor and four motor boards')],['date',q('2026-11-11')],['rev',q('B - THT / wired')]]]
m.liblist=['lib_symbols']+[copy.deepcopy(x) for x in m.liblist[1:] if val(x[1]).startswith('PowerDistro:')];m.out.append(m.liblist)
records=[]
def module(name,labels):
 # Pin names are existing board connector contacts, not physical footprint pins.
 lines=['symbol',q('System:'+name),['pin_names',['offset',0.5]],['in_bom','no'],['on_board','no']]
 h=max(8.89,(len(labels)-1)*2.54/2+3.81)
 lines += [m.prop('Reference','A',0,-h-3),m.prop('Value',name,0,h+3)]
 graphic=['symbol',q(name+'_0_1'),['rectangle',['start',-25.4,h],['end',25.4,-h],['stroke',['width',.254],['type','default']],['fill',['type','background']]]]
 unit=['symbol',q(name+'_1_1')]
 for i,label in enumerate(labels):
  y=round(((len(labels)-1)/2-i)*2.54,4)
  unit.append(['pin','passive','line',['at',-30.48,y,0],['length',5.08],['name',q(label),['effects',['font',['size',1,1]]]],['number',q(str(i+1)),['effects',['font',['size',1,1]]]]])
 lines += [graphic,unit];m.liblist.append(lines);return 'System:'+name

def put(ref,lib,value,nets,x,y,category,notes=''):
 m.place(ref,lib,value,{str(i+1):n for i,n in enumerate(nets)},x,y,True)
 records.append({'ref':ref,'value':value,'category':category,'notes':notes,'pins':{str(i+1):n for i,n in enumerate(nets)}})
# Batteries: terminal maps explicitly drawn; only main current leads form the series joint.
bat=module('LiPo_2S',['MAIN_POS','MAIN_NEG'])
put('BT101',bat,'Pack A - lower 2S',['PACK_MID','GND'],70,65,'existing battery','Main leads; no balance-ground return')
put('BT102',bat,'Pack B - upper 2S',['PACK_PLUS','PACK_MID'],220,65,'existing battery','Pack A positive joins pack B negative with heavy wire')
put('F101','PowerDistro:Fuse','MAIN FUSE - size to wiring',['PACK_PLUS','FUSED_PACK'],355,65,'new wired','At battery positive; value pending actual input budget')
put('SW101','PowerDistro:SW_SPST','MASTER DC DISCONNECT',['FUSED_PACK','VBAT_SWITCHED'],485,65,'new wired','DC rating and wire-current capability required')
# Separate existing-board supplies.
put('F102','PowerDistro:Fuse','MONITOR - 1A provisional',['VBAT_SWITCHED','MON_VBAT'],50,135,'new wired','Verify monitor input/inrush and wire protection')
mon=module('Monitor_existing',['J1.1_VBAT','J1.2_GND','J10.3_PACK_A_POS','J11.3_PACK_B_POS','MON_J3-J6.1_3V3_OUT','J8.1_ARM','J9.1_STOP','J8.2_J9.2_GND'])
put('A101',mon,'MONITOR - already assembled',['MON_VBAT','GND','PACK_MID','PACK_PLUS','MON_3V3','ARM_CONTACT','STOP_CONTACT','GND'],165,153,'existing board','Onboard RECOM 5V and ESP32 3V3; MAX706/permit gate already present')
put('F103','PowerDistro:Fuse','ZYNQ INPUT - 3A provisional',['VBAT_SWITCHED','ZYNQ_VIN'],300,135,'new wired','Input side fuse; verify converter inrush')
dc=module('DC_converter_external',['VIN_POS','VIN_NEG','VOUT_POS','VOUT_NEG'])
put('PS102',dc,'5V >=3A DC/DC',['ZYNQ_VIN','GND','ZYNQ_5V','GND'],400,135,'new external module','Selection pending; full 4S input; screw/wire or THT terminals, no hand SMD')
zybo=module('Zybo_Z7_20_existing',['J17_CENTER_5V','J17_SHELL_GND','PMOD_3V3_OUT'])
put('A102',zybo,'ZYBO Z7-20 - JP6 WALL',['ZYNQ_5V','GND','FPGA_3V3'],525,160,'existing board','Onboard SW4 power and SW0 maintenance; never connect 12V')
put('SW102','PowerDistro:SW_Push','ARM - existing NO button',['ARM_CONTACT','GND'],80,205,'existing switch','Monitor J8; request only, not a power switch')
# NC switch must be a normally closed graphical symbol, not the NO pushbutton.
std=parse(Path('/usr/share/kicad/symbols/Switch.kicad_sym').read_text());nc=copy.deepcopy(next(s for s in kids(std,'symbol') if val(s[1])=='SW_Push_Open'));nc[1]=q('PowerDistro:SW_Push_Open');m.liblist.append(nc)
put('SW103','PowerDistro:SW_Push_Open','STOP - existing NC button',['STOP_CONTACT','GND'],220,205,'existing switch','Monitor J9; keep series STOP harness on monitor/motors')
put('F104','PowerDistro:Fuse','MOTOR INPUT - size to converter',['VBAT_SWITCHED','MOTOR_VIN'],50,275,'new wired','Input fuse not output 20A; allow boost/input losses, coordinate cable')
put('PS101',dc,'12V DC/DC - 20A target',['MOTOR_VIN','GND','VIN12','GND'],155,275,'new external module','Full loaded 4S input range; buck-boost if regulated 12V required at low battery; model pending')
# Native hierarchical page, with boundary global labels used by root and child.
m.out.append(['sheet',['at',235,240],['size',95,63.5],['stroke',['width',.254],['type','default']],['fill',['color',0,0,0,0]],['uuid',q(sheetid)],['property',q('Sheetname'),q('Motor bus / THT surge clamp'),['at',235,238.73,0],['effects',['font',['size',1.27,1.27]],['justify','left','bottom']]],['property',q('Sheetfile'),q('motor-bus.kicad_sch'),['at',235,304.77,0],['effects',['font',['size',1.27,1.27]],['justify','left','top']]],['instances',['project',q('power-distro'),['path',q('/'+rootid),['page',q('2')]]]]])
m.text('Input: VIN12 / GND',242,255);m.text('RUN + PRECHARGE switches',242,265);m.text('Shared clamp, four branch fuses',242,275);m.text('Outputs: M0_PWR ... M3_PWR',242,285)
m.text('Existing protection is reused:',360,242,2)
for i,t in enumerate(['Monitor: battery sensing / STOP / ARM / permits','Motor: ITRIP, INA226, local 5V, bulk capacitors','Zybo: onboard regulators / SW4 / SW0','Only missing system supply and surge functions added']):m.text(t,360,254+i*9,1.5)
motor=module('Motor_board_existing',['J1.1_12V','J1.2_GND','J4.1_MON_3V3','J3.1_FPGA_3V3'])
for i,x in enumerate([75,220,365,510]):put('A'+str(103+i),motor,'MOTOR BOARD '+str(i),[f'M{i}_PWR','GND','MON_3V3','FPGA_3V3'],x,355,'existing board','Retain all original MON/FPGA signal harnesses; local L7805 powers encoder')
m.text('1. TWO 2S PACKS IN SERIES: 4S 12.0-16.8V; monitor raw pack voltages',20,22,2)
m.text('2. INDEPENDENT LOGIC BRANCHES - do not duplicate onboard regulators',20,108,2)
m.text('3. MOTOR SUPPLY + SHARED SURGE SUB-SHEET',20,229,2)
m.text('4. EXISTING MOTOR BOARDS - four instances of the same assembled PCB',20,323,2)
m.text('J10/J11: only pin 3 populated electrically; pins 1/2 remain NC. Never add balance-ground or duplicate series wiring.',20,389,1.5)
m.text('Balance sense stays battery-live with master OFF. No BMS, charging or automatic pack disconnect added; USB may keep logic powered.',20,398,1.4)
# Exclude board/module symbols from manufacturing BOM; they are assembly boundaries.
for obj in m.out:
 if not isinstance(obj,list):continue
 if obj[0]=='label' and val(obj[1]) in boundary:
  obj[0]='global_label';obj.insert(2,['shape','bidirectional'])
 if obj[0]=='symbol':
  lid=val(one(obj,'lib_id')[1])
  if lid.startswith('System:'):
   one(obj,'in_bom')[1]='no'
   # Keep module reference/value clear of the larger monitor symbol body.
   ref=next(pr for pr in kids(obj,'property') if val(pr[1])=='Reference')
   value=next(pr for pr in kids(obj,'property') if val(pr[1])=='Value')
   at=one(obj,'at'); h=12.7 if 'Monitor_existing' in lid else 8.89
   one(ref,'at')[2]=float(at[2])-h-3.81
   one(value,'at')[2]=float(at[2])+h+3.81
(P/'power-distro.kicad_sch').write_text(dump(m.out)+'\n')
# Store custom system definitions and NC switch alongside local libraries.
systemlib=['kicad_symbol_lib',['version',20241209],['generator',q('power-distro')]]
for l in m.liblist[1:]:
 if val(l[1]).startswith('System:'):
  z=copy.deepcopy(l);z[1]=q(val(z[1]).split(':',1)[1]);systemlib.append(z)
(P/'System.kicad_sym').write_text(dump(systemlib)+'\n')
table=parse((P/'sym-lib-table').read_text());table.append(['lib',['name',q('System')],['type',q('KiCad')],['uri',q('${KIPRJMOD}/System.kicad_sym')],['options',q('')],['descr',q('Existing board interfaces / external modules')]])
(P/'sym-lib-table').write_text(dump(table)+'\n')
lib=parse((P/'PowerDistro.kicad_sym').read_text());n=copy.deepcopy(nc);n[1]=q('SW_Push_Open');lib.append(n);(P/'PowerDistro.kicad_sym').write_text(dump(lib)+'\n')
(P/'system-intent.json').write_text(json.dumps(records,indent=2)+'\n')
with (P/'system-bom.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['Reference','Qty','Description','Status','Notes'])
 for c in records:w.writerow([c['ref'],1,c['value'],c['category'],c['notes']])
# Consolidate new components separately from already-built equipment.
rows=list(csv.reader((P/'motor-bus-bom.csv').open()))
with (P/'bom.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerows(rows)
 for c in records:
  if c['category'].startswith('new'):w.writerow([c['ref'],1,c['value'],'Selection pending',c['category'],c['notes']])
pro=json.loads((P/'power-distro.kicad_pro').read_text());pro['schematic']['top_level_sheets']=[{'filename':'power-distro.kicad_sch','name':'power-distro','uuid':rootid}];pro['sheets']=[[rootid,''],[sheetid,'Motor bus / THT surge clamp']];(P/'power-distro.kicad_pro').write_text(json.dumps(pro,indent=2)+'\n')
print('Wrote full battery-to-boards hierarchy and THT BOM')
