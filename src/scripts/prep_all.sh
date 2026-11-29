B=/home/claude/bvenv/bin/python
run(){ $B scripts/prep_meshy.py -- "$@" 2>&1 | grep -E "PREP|Error|error" ; }
run trunk_base 60000 base 4000 &
run trunk_mid 50000 base 3500 &
run crown_fork 50000 base 4000 &
run limb_long 20000 +x 1200 &
wait
run limb_fork 16000 -z 1200 &
run root_arch 20000 base 1500 &
run canopy_cluster 24000 top 0 &
run deck_crescent 18000 base 1500 &
wait
run great_hall 30000 base 2500 &
run pod_house 14000 top 1000 &
run hammock_cot 6000 base 0 &
run vine_bridge 8000 center 600 &
wait
run seed_lantern 3000 top 0 &
run elevator_pod 12000 base 1200 &
run hearth 8000 base 300 &
run spiral_stair 14000 base 1500 &
wait
run glow_moth 4000 center 0 &
run bark_critter 5000 base 0 &
run roost_perch 7000 base 500 &
run glow_flora 8000 base 0 &
wait
