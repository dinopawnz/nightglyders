B=/home/claude/bvenv/bin/python; M=/home/claude/ng/meshy/models
run(){ src=$1; shift; $B scripts/prep2.py -- $M/$src.glb "$@" > /tmp/v3_$1.log 2>&1; echo "$1 exit $? $(grep -o 'PREP2.*' /tmp/v3_$1.log | cut -c1-90)"; }
run trunk_mid trunk_mid 90000 base 3500 tile bark cylY 148 74 148 6
run root_arch root_arch 25000 base 1200 tile bark cylX 68 61 54 5
run deck_crescent deck_crescent 30000 base 1500 tile planks tri 110 5.2 110 4
run vine_bridge vine_bridge 12000 center 600 tile planks tri 25 4 6.5 3
run cave_wall cave_wall 40000 base 0 tile rock tri 44 44 44 8
