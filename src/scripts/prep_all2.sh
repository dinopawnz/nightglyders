B=/home/claude/bvenv/bin/python
run(){ $B scripts/prep_meshy.py -- "$@" 2>&1 | grep -E "PREP|rror" ; }
run limb_long 12000 +x 1000 &
run canopy_cluster 10000 top 0 &
run root_arch 12000 base 1200 &
run pod_house 6000 top 600 &
wait
run hammock_cot 2500 base 0 &
run seed_lantern 1500 top 0 &
run bark_critter 3000 base 0 &
run glow_flora 4000 base 0 &
wait
run glow_moth 2500 center 0 &
run glow_pad 8000 base 800 &
run roost_perch 5000 base 400 &
run great_hall 24000 base 2000 &
wait
