B=/home/claude/bvenv/bin/python; M=/home/claude/ng/meshy/models
run(){ src=$1; shift; $B scripts/prep2.py -- $M/$src.glb "$@" > /tmp/v3_$1.log 2>&1; echo "$1 exit $? $(grep -o 'PREP2.*' /tmp/v3_$1.log | cut -c1-90)"; }
run trunk_base trunk_base 100000 base 4000 tile bark cylY 130 70 130 6 &
run trunk_mid trunk_mid 90000 base 3500 tile bark cylY 148 74 148 6 &
wait
run crown_fork crown_fork 90000 base 4000 tile bark cylY 124 82 124 6 &
run root_arch root_arch 25000 base 1200 tile bark cylX 68 61 54 5 &
wait
run canopy_cluster canopy_cluster 12000 top 0 tile leaves tri 58 38 58 7 &
run deck_crescent deck_crescent 30000 base 1500 tile planks tri 110 5.2 110 4 &
wait
run great_hall great_hall 40000 base 2000 tile planks tri 18 18 18 4 &
run vine_bridge vine_bridge 12000 center 600 tile planks tri 25 4 6.5 3 &
wait
run glow_pad lily_floor 20000 base 2000 tile mushroom tri 95 95 95 6 &
run roost_perch giant_shroom 12000 base 500 tile mushroom tri 16 16 16 3 &
wait
run cave_wall cave_wall 40000 base 0 tile rock tri 44 44 44 8 &
run shelf_fungus shelf_fungus 12000 base 600 tile mushroom tri 11 11 11 3 &
wait
run forest_floor forest_floor 80000 center 0 tile moss tri 380 200 380 8 &
run glow_pad glow_pad 10000 base 800 atlas 2048 &
wait
run roost_perch roost_perch 8000 base 400 atlas 2048 &
run pod_house pod_house 12000 top 0 atlas 2048 &
wait
run hammock_cot hammock_cot 5000 base 0 atlas 1024 &
run seed_lantern seed_lantern 3000 top 0 atlas 1024 &
wait
run elevator_pod elevator_pod 15000 base 1200 atlas 2048 &
run hearth hearth 12000 base 300 atlas 2048 &
wait
run bark_critter bark_critter 6000 base 0 atlas 1024 &
run glow_moth glow_moth 4000 center 0 atlas 1024 &
wait
run glow_flora glow_flora 4000 base 0 atlas 2048 &
wait
