#!/bin/sh
# Apercu rapide : ./preview.sh core_016:0,9,18 push_001:0,21  ->  preview/planche.png
rm -f out/*/t*.png
for a in "$@"; do MINI=1 SPP=8 python3 render.py "${a%:*}" mix "${a#*:}" 2>&1 | grep -E 'Error:|line '; done
python3 sheet.py 4 $(for a in "$@"; do ls out/"${a%:*}"_mix/t*.png; done)
