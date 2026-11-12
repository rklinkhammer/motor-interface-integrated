#!/usr/bin/env python3
"""Independent exported-netlist assertions and first-order sizing checks.
No transistor-level or hardware qualification is claimed.
"""
import itertools,json,subprocess,xml.etree.ElementTree as ET
from pathlib import Path
P=Path(__file__).resolve().parents[1]
E=P/'evidence';E.mkdir(exist_ok=True)
subprocess.run(['kicad-cli','sch','erc','--format','json','--exit-code-violations','-o',str(E/'erc.json'),str(P/'power-distro.kicad_sch')],check=True)
subprocess.run(['kicad-cli','sch','export','netlist','--format','kicadxml','-o',str(E/'netlist.xml'),str(P/'power-distro.kicad_sch')],check=True)
r=ET.parse(E/'netlist.xml').getroot();nets={n.get('name'):{(x.get('ref'),x.get('pin')) for x in n} for n in r.find('nets')}
def connected(*pins):
    assert any(set(pins)<=n for n in nets.values()),pins
connected(('C8','1'),('C9','1'),('C10','1'),('J7','1'))
connected(('C8','2'),('C9','2'),('C10','2'),('J7','2'))
connected(('U2','3'),('R1','2'),('R2','1'),('R3','2'))
connected(('U2','2'),('U3','1'),('U3','3'),('R5','2'),('U2','6'))
connected(('U2','1'),('R3','1'),('R4','2'),('U4','2'))
connected(('U4','6'),('U4','7'),('R6','1'))
connected(('Q1','1'),('R6','2'),('R7','1'))
connected(('Q1','2'),('R9','2'),('R10','2'),('D2','1'),('D2','3'),('J8','2'))
connected(('D1','1'),('D1','3'),('J1','1'))
connected(('D1','2'),('SW1','1'),('SW2','1'),('J2','1'))
connected(('SW2','2'),('R8','1'))
connected(('SW1','2'),('R8','2'),('R9','1'),('R10','1'),('C8','1'),('D2','2'),('U1','1'),('J2','2'))
connected(('U1','3'),('U2','8'),('U4','1'),('U4','8'),('C5','1'))
connected(('J1','2'),('Q1','3'),('C8','2'),('C5','2'),('U1','2'),('U2','4'),('U3','2'),('U4','4'),('U4','5'))
for i in range(4):connected(('J'+str(i+3),'1'),('F'+str(i+1),'2'))
for n in nets.values():
 assert not {('J1','1'),('C8','1')}<=n,'Reverse blocking/precharge bypassed'
 assert not {('C8','1'),('C8','2')}<=n,'Bus short'
 assert not {('U1','3'),('U1','2')}<=n,'5 V short'
 assert not {('R9','1'),('Q1','2')}<=n,'Brake resistor bypassed'
# Root system connectivity, including cross-sheet boundaries.
connected(('BT101','1'),('BT102','2'),('A101','3'))
connected(('BT102','1'),('F101','1'),('A101','4'))
connected(('F101','2'),('SW101','1'))
connected(('SW101','2'),('F102','1'),('F103','1'),('F104','1'))
connected(('F102','2'),('A101','1'))
connected(('F103','2'),('PS102','1'))
connected(('PS102','3'),('A102','1'))
connected(('F104','2'),('PS101','1'))
connected(('PS101','3'),('J1','1'))
connected(('SW102','1'),('A101','6'))
connected(('SW103','1'),('A101','7'))
for i in range(4):
 connected(('A'+str(103+i),'1'),('F'+str(i+1),'2'))
 connected(('A'+str(103+i),'3'),('A101','5'))
 connected(('A'+str(103+i),'4'),('A102','3'))
 connected(('A'+str(103+i),'2'),('BT101','2'),('A101','2'),('A102','2'))
rails=[('A101','1'),('PS102','3'),('PS101','3'),('A101','5'),('A102','3'),('BT101','2')]
for n in nets.values():
 assert len(set(rails)&n)<=1, 'Independent supply rails shorted'
for c in r.find('components'):
 fp=c.findtext('footprint','')
 assert '_SMD' not in fp and '0805' not in fp, (c.get('ref'),fp)
for ref in ['R'+str(i) for i in range(1,8)]+['C1','C2','C3','C4','C6','C7']:
 c=next(c for c in r.find('components') if c.get('ref')==ref)
 assert '_THT:' in c.findtext('footprint',''), ref

# Exact comparator positive-feedback threshold, including loaded pull-up.
def levels(rt=43200,rb=10000,rf=432000,rp=4700,ref=2.495,vcc=5,vl=.2):
 vh=(vcc/rp+ref/rf)/(1/rp+1/rf)
 return (ref*(1+rt/rb+rt/rf)-vl*rt/rf,ref*(1+rt/rb+rt/rf)-vh*rt/rf)
nom=levels();corners=[]
# 1% resistor tolerances; reference initial 0.5% + 14mV drift allowance;
# comparator 5mV offset + 250nA bias across input Thevenin impedance.
for signs in itertools.product([-1,1],repeat=7):
 rt,rb,rf,rp=[v*(1+.01*s) for v,s in zip([43200,10000,432000,4700],signs[:4])]
 ref=2.495+signs[4]*(2.495*.005+.014+.005+.0021)
 corners.append(levels(rt,rb,rf,rp,ref,5+signs[5]*.25,.2+signs[6]*.2))
assert min(x[0]-x[1] for x in corners)>.3
# First-order current-source regenerative pulse: capacitor + switched resistor,
# 10us control latency, no parasitic inductance/ESR/device startup model.
def pulse(amps):
 dt=1e-6;c=.0141;v=12.;on=False;pending=None;peak=v;energy=0
 for i in range(120000):
  t=i*dt;regen=amps if .01<=t<.11 else 0
  desired=(v>=nom[0]) if not on else (v>nom[1])
  if desired!=on:
   if pending is None:pending=i+10
   if i>=pending:on=desired;pending=None
  else:pending=None
  dump=v/1.5 if on else 0
  v+=dt*(regen-dump-v/1000)/c
  energy+=dt*v*dump;peak=max(peak,v)
 return {'regen_A':amps,'peak_V':round(peak,4),'dump_J':round(energy,4)}
results=[pulse(a) for a in [1,5,8,12]]
assert all(x['peak_V']<14 for x in results[:3]);assert results[-1]['peak_V']>15
report={'netlist_checks':'PASS','erc':'PASS zero violations','nominal_on_off_V':nom,'corner_on_V':[min(x[0] for x in corners),max(x[0] for x in corners)],'corner_off_V':[min(x[1] for x in corners),max(x[1] for x in corners)],'model_limits':'Ideal RC/current source; 10us assumed latency; no parasitics/thermal/device startup; 12A is deliberately beyond absorption capacity','pulse_results':results,'precharge_R_ohm':10,'precharge_initial_A_at_12V':1.2,'precharge_peak_W_at_12V':14.4,'capacitor_energy_J_at_12V':.5*.0141*12**2,'precharge_five_tau_s_including_4x220uF':5*10*(.0141+4*.000220),'dump_A_at_13_5V':9,'dump_W_at_13_5V':121.5,'hardware_tested':False}
(E/'calculations.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
