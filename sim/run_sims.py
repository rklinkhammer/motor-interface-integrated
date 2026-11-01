#!/usr/bin/env python3
"""Run all ngspice decks, parse RESULT lines, assert acceptance criteria.
Exits non-zero on any deck failure or criterion miss."""
import re
import subprocess
import sys
import os

os.chdir(os.path.dirname(os.path.abspath(__file__)))

# (deck, [(regex over its RESULT lines, check fn, description)])
CHECKS = [
    ("stop_chain", [
        (r"permits_all_high v_final (\S+)", lambda v: v >= 2.6,
         "open chain >= 2.6 V with permits high"),
        (r"permits_all_low v_final (\S+)", lambda v: v >= 2.6,
         "open chain >= 2.6 V with ALL permits low (worst case, 3.3k pull-up)"),
        (r"t_rise_to_VIH (\S+)", lambda v: v <= 1.1e-3,
         "V_IH crossed within ~100 us of the 1 ms contact opening"),
    ]),
    ("i2c_rise", [
        (r"Cbus 200p trise_30_70 (\S+)", lambda v: v <= 1e-6,
         "4.7k pull-up legal at 200 pF"),
        (r"Cbus 400p Rpu 2.2k trise_30_70 (\S+)", lambda v: v <= 1e-6,
         "2.2k mitigation legal at 400 pF"),
    ]),
    ("adc_frontend", [
        (r"v_settled (\S+)", lambda v: abs(v - 1.515) < 0.008,
         "divider within 0.5% of 1.515 V (1M/220k ratio)"),
        (r"sample_droop (\S+)", lambda v: abs(v) < 0.005,
         "S/H droop < 5 mV with discharged sample cap"),
        (r"v_fault_clamped (\S+)", lambda v: v < 3.1,
         "bounding 16.8 V fault stays inside the ADC range (clamp non-conducting)"),
        (r"clamp_current_into_rail (\S+)", lambda v: abs(v) < 1e-7,
         "clamp diode carries only leakage during the bounding fault"),
    ]),
    ("bus12_transient", [
        (r"C1=220u v_peak (\S+)", lambda v: v <= 22.5,
         "bus peak below 0.9x C1's 25 V rating"),
        (r"C1=220u E_tvs (\S+)", lambda v: v > 0.5,
         "flags that the assumed-waveform energy demands waveform-specific TVS qualification (not a survival/failure verdict)"),
    ]),
]

fail = 0
for deck, checks in CHECKS:
    r = subprocess.run(["ngspice", "-b", deck + ".cir"],
                       capture_output=True, text=True)
    if r.returncode != 0:
        print("=== %s ===\nFAIL: ngspice exited %d\n%s"
              % (deck, r.returncode, r.stderr[-500:]))
        fail += 1
        continue
    if "error" in r.stderr.lower():
        print("=== %s ===\nFAIL: ngspice reported errors:\n%s"
              % (deck, r.stderr[-500:]))
        fail += 1
        continue
    results = [l for l in r.stdout.splitlines() if l.startswith("RESULT")]
    print("=== %s ===" % deck)
    for l in results:
        print(l)
    for rx, fn, desc in checks:
        m = None
        for l in results:
            m = re.search(rx, l)
            if m:
                break
        if not m:
            print("FAIL (no result): %s" % desc)
            fail += 1
            continue
        v = float(m.group(1))
        ok = fn(v)
        print("%s: %s" % ("PASS" if ok else "FAIL", desc))
        fail += 0 if ok else 1
print("\n%d failure(s)" % fail)
sys.exit(1 if fail else 0)
