#!/bin/sh
# Run all ngspice decks headlessly and print the RESULT lines.
# Each deck maps to an ISSUES.md gate; see sim/README.md.
set -e
cd "$(dirname "$0")"
for d in stop_chain i2c_rise adc_frontend bus12_transient; do
  echo "=== $d ==="
  ngspice -b "$d.cir" 2>/dev/null | grep -E "^RESULT" || echo "DECK FAILED: $d"
done
