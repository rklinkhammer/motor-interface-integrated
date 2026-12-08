"""Omit ground ratsnest from the router; ground is completed by filled pours.
This changes only temporary DSN routing input, never the PCB/schematic pin nets.
Native DRC and ground connectivity validation are mandatory after import/refill.
"""
from pathlib import Path
R=Path(__file__).resolve().parents[1];path=R/'monitor-board.dsn';s=path.read_text();start=s.index('(net GND');depth=0;end=None
for i in range(start,len(s)):
 if s[i]=='(':depth+=1
 elif s[i]==')':
  depth-=1
  if depth==0:end=i+1;break
assert end;s=s[:start]+'(net GND)'+s[end:];path.write_text(s)
