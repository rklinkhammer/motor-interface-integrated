#!/bin/sh
# Export the panel fabrication package: gerbers (INCLUDING the Cmts.User
# scoring layer), drill files, FAB-NOTES.txt and a top preview, zipped.
set -e
cd "$(dirname "$0")/../panel"
rm -f gerbers/* dmotor-panel-gerbers.zip
kicad-cli pcb export gerbers \
  --layers F.Cu,B.Cu,F.Mask,B.Mask,F.SilkS,B.SilkS,Edge.Cuts,Cmts.User \
  -o gerbers dmotor-panel.kicad_pcb
kicad-cli pcb export drill -o gerbers dmotor-panel.kicad_pcb
cp FAB-NOTES.txt gerbers/
(cd gerbers && zip -q ../dmotor-panel-gerbers.zip *)
kicad-cli pcb export svg --layers F.Cu,F.SilkS,Edge.Cuts --page-size-mode 2 \
  -o dmotor-panel-top.svg dmotor-panel.kicad_pcb
echo "panel package exported ($(unzip -l dmotor-panel-gerbers.zip | tail -1))"
