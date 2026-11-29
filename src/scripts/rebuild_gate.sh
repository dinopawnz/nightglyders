#!/bin/bash
# layout -> trunk walls -> crown gate cut -> page
set -e
cd /home/claude/ng
python3 scripts/city.py | tail -1
/home/claude/bvenv/bin/python scripts/limb_cut.py 2>&1 | grep -E "LIMBCUT|proxy|rror"
python3 scripts/finish3.py limb_long_c:tile:2048:lit | tail -1
python3 scripts/trunk_proxy.py | tail -1
A=$(python3 -c "import json;print(json.load(open('/home/claude/ng/meshy/city.json'))['crown_gate'][0]+2.5)")
echo "crown gate az $A"
CUTDIR=/home/claude/ng/meshy/v3/ RAW=_raw SUFFIXES= timeout 1500 /home/claude/bvenv/bin/python scripts/cut_doors.py -- crown_fork crown_fork_d 200 124 82 0 "[[$A, 239.5, 18, 40, [48.5, 62.0]], [$A, 214.0, 18, 70, [60.5, 110]]]" 2>&1 | grep -E "CUT|rror|cutter|fixed"
python3 scripts/finish3.py crown_fork_d:tile:4096 | tail -1
python3 scripts/make_mml.py | tail -1
