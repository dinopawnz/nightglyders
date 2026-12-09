"""v11 new sign words (same Cinzel gold look as words3.py).  usage: bvenv/bin/python words4.py  -> glb/ then copied to meshy/v3"""
import sys, runpy, shutil
src = open("/home/claude/ng/scripts/words3.py").read().split("for k, txt in")[0]
exec(src)
NEW = {"wd_crown": "Treehouse", "wd_climb": "The Climb", "wd_glydept": "Glyde Point", "wd_updraft": "The Updraft", "wd_rest": "Rest"}
for k, txt in NEW.items():
    word(txt, k); shutil.copy("/home/claude/ng/glb/%s.glb" % k, "/home/claude/ng/meshy/v3/%s.glb" % k)
print("words", list(NEW))
