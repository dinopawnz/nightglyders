#!/bin/bash
# v9: rebuild EVERY collider as a closed, outward-facing solid made from what you see (own_solid.py). Run this LAST, after any
# script that writes models (own_small / own_deck / own_tunnel / own_island / own_hollow ... still write their old open-sheet _col).
B=/home/claude/bvenv/bin/python; V=/home/claude/ng/meshy/v3; S=/home/claude/ng/scripts
run() { n=$1; src=$2; shift 2; $B $S/own_solid.py -- $src $V/${n}_col.glb "$@" 2>&1 | grep -E "^solid|Error|Traceback" | sed "s/^/$n: /"; }
run own_island $V/own_island.glb --tris 20000 --thick 2.0 --tmin 0.3
run own_cave $V/own_cave.glb --tris 20000 --thick 2.0 --tmin 0.3
run own_hollow $V/own_hollow.glb --tris 26000 --thick 1.5 --tmin 0.2
for t in own_tunnel1 own_tunnel2 own_tunnel_gate; do run $t $V/$t.glb --tris 5000 --thick 1.0 --tmin 0.1; done
for d in own_deck1 own_deck2; do run $d $V/$d.glb --tris 9000 --thick 0.8 --tmin 0.05; done
for b in own_bridge1 own_bridge2 own_bridge_ramp; do run $b $V/$b.glb --tris 8000 --thick 0.5 --tmin 0.05; done
run own_trunk_back $V/own_trunk_back.glb --tris 30000 --thick 1.0 --tmin 0.3 --planar 0
for a in "trunk_base_e 130,70,130" "trunk_mid_e 148,74,148" "crown_fork_e 124,82,124"; do set -- $a; run $1 $V/$1.glb --tris 16000 --thick 1.5 --tmin 0.2 --scale $2 --drop-small 1.0; done
run limb_long $V/limb_long.glb --tris 6000 --voxel 0.25 --scale 74,86,86
$B $S/own_cutcol.py -- $V/limb_long_col.glb $V/limb_long_c_col.glb 2>&1 | grep "cut solid" | sed "s/^/limb_long_c: /"
run hearth $V/hearth.glb --hf 0.3 --hf-depth -1 --scale 4,4,4 --cut 0,0,0.55,0.42
run hammock_cot $V/hammock_cot.glb --hf 0.12 --hf-depth 0.15 --hf-split 1.8 --scale 2.4,2.4,2.4
run great_hall $V/great_hall.glb --tris 9000 --voxel 0.2 --scale 15,15,15 --drop-small 0.5
run root_arch $V/root_arch.glb --tris 9000 --voxel 0.4 --scale 65,58,52 --drop-small 1.0
