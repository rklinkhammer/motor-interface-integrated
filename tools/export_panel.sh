#!/bin/sh
# Export fabrication packages for BOTH panels: gerbers (INCLUDING the
# Cmts.User scoring layer), drill files, FAB-NOTES and a top preview, each
# zipped separately.
set -e
cd "$(dirname "$0")/../panel"
for P in dmotor-panel dmotor-panel-duo; do
  rm -rf "gerbers-$P" "$P-gerbers.zip"
  mkdir -p "gerbers-$P"
  kicad-cli pcb export gerbers \
    --layers F.Cu,B.Cu,F.Mask,B.Mask,F.SilkS,B.SilkS,Edge.Cuts,Cmts.User \
    -o "gerbers-$P" "$P.kicad_pcb"
  kicad-cli pcb export drill -o "gerbers-$P" "$P.kicad_pcb"
  cp "$P-FAB-NOTES.txt" "gerbers-$P/FAB-NOTES.txt"
  (cd "gerbers-$P" && zip -q "../$P-gerbers.zip" *)
  kicad-cli pcb export svg --layers F.Cu,F.SilkS,Edge.Cuts --page-size-mode 2 \
    -o "$P-top.svg" "$P.kicad_pcb"
  echo "$P: $(unzip -l "$P-gerbers.zip" | tail -1)"
done
