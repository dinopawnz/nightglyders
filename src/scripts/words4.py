"""v11 new sign words (same Cinzel gold look as words3.py).  usage: bvenv/bin/python words4.py  -> glb/ then copied to meshy/v3"""
import sys, runpy, shutil
src = open("/home/claude/ng/scripts/words3.py").read().split("for k, txt in")[0]
exec(src)
NEW = {"wd_crown": "Treehouse", "wd_climb": "The Climb", "wd_glydept": "Glyde Point", "wd_updraft": "The Updraft", "wd_rest": "Rest",
       # v11c: wayfinding inside the treehouse
       "wd_lookout": "Up to the Lookout", "wd_down": "Down to the Lift", "wd_balcony": "Balcony", "wd_lift": "Lift"}
NEW.update({"wd_bounce": "Bounce Mushroom", "wd_secret": "Secret Lookout", "wd_found": "You found it!"})     # v11e
if "--keys" in sys.argv: NEW = {k: v for k, v in NEW.items() if k in sys.argv[sys.argv.index("--keys") + 1].split(",")}
if "--only-new" in sys.argv: NEW = {k: v for k, v in NEW.items() if k in ("wd_lookout", "wd_down", "wd_balcony", "wd_lift")}
for k, txt in NEW.items():
    word(txt, k); shutil.copy("/home/claude/ng/glb/%s.glb" % k, "/home/claude/ng/meshy/v3/%s.glb" % k)
print("words", list(NEW))
