"""v11 new sign words (same Cinzel gold look as words3.py).  usage: bvenv/bin/python words4.py  -> glb/ then copied to meshy/v3"""
import sys, runpy, shutil
src = open("/home/claude/ng/scripts/words3.py").read().split("for k, txt in")[0]
exec(src)
NEW = {"wd_crown": "Treehouse", "wd_climb": "The Climb", "wd_glydept": "Glyde Point", "wd_updraft": "The Updraft", "wd_rest": "Rest",
       # v11c: wayfinding inside the treehouse
       "wd_lookout": "Up to the Lookout", "wd_down": "Down to the Lift", "wd_balcony": "Balcony", "wd_lift": "Lift"}
NEW.update({"wd_bounce": "Bounce Mushroom", "wd_secret": "Secret Lookout", "wd_found": "You found it!"})     # v11e
NEW.update({"wd_rr1": "Stand on a coloured lily pad", "wd_rr2": "When the music stops, a few roosts rise",
            "wd_rr3": "Jump on a glowing roost - dark means full", "wd_rr4": "Not on a roost when the pads drop? Out!",
            "wd_rr5": "Last crew standing wins"})     # v11g: how to play Roost Rush (owner: "im very confused by the game")
NEW.update({"wd_glowcap": "Glowcap Trail", "wd_mothride": "Moth Ride", "wd_guardian": "The Root Guardian"})     # v11h: the floating mushroom caps round the tree
if "--keys" in sys.argv: NEW = {k: v for k, v in NEW.items() if k in sys.argv[sys.argv.index("--keys") + 1].split(",")}
if "--only-new" in sys.argv: NEW = {k: v for k, v in NEW.items() if k in ("wd_lookout", "wd_down", "wd_balcony", "wd_lift")}
for k, txt in NEW.items():
    word(txt, k); shutil.copy("/home/claude/ng/glb/%s.glb" % k, "/home/claude/ng/meshy/v3/%s.glb" % k)
print("words", list(NEW))
