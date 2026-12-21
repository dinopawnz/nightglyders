"""raid_src.js (ice castle) -> scripts/raid_ng.js (the NightGlyders cave): THE CORRUPTED ROOT GUARDIAN"""
import re
s = open("/home/claude/raid/raid_src.js").read()
def rep(a, b, n=1):
    global s
    assert s.count(a) >= 1, a[:80]
    s = s.replace(a, b) if n == 0 else s.replace(a, b, n)
# --- hooks into the NightGlyders page (the arena sits on the cave floor at D.RAID.c)
s = """    // v11i THE CAVE RAID (owner: "this game wont work anyways ... we should play this game. the game from the ice castle ... reskin it to fit
    // the nightglyder theme"). The ice castle's raid, ported whole: same rules, same attacks, same remote. Changes for the tree:
    //  - the arena opens on the cave floor (D.RAID.c), not out of a castle's Great Hall (nothing to hide, no crown to lift)
    //  - THE CORRUPTED ROOT GUARDIAN (Meshy, made for this): a root titan on a root mound, floating root fists; thorns, not ice spikes
    //  - no song yet (owner: "remove the frozen song from it until i give you a new one"); its sounds stay
    //  - the invisible wall only goes up when the fight starts, so people can walk in while it is boarding
    const RAID_AT = D.RAID, RAID_HIDE = [], bedHold = () => {};
""" + s
rep('const FLOOR = 36.05, ARENA = 100, BOARD_MS = 45000, ARM_MS = 10000, CROWN_UP = 95;', 'const ARENA = 100, BOARD_MS = 45000, ARM_MS = 10000;')
rep('BODY_S = 15.5, BODY_Y = 11.4, HEART = [0, 20, 1.5]', 'BODY_S = RAID_AT.body_s, BODY_Y = RAID_AT.body_y, HEART = RAID_AT.heart')
rep('G: el("m-group", { y: FLOOR }),', 'G: el("m-group", { x: RAID_AT.c[0], y: RAID_AT.c[1], z: RAID_AT.c[2] }, STAGE),')
# no crown to lift
s = re.sub(r"\n        // the crown rides up on a group.*?\n        R\.ca = el\(\"m-attr-anim\".*?\n", "\n", s, flags=re.S)
s = re.sub(r"\n        \{ const cw = R\.cw, old = R\.ca.*?cw\.remove\(\); \}\); \} \}\n", "\n", s, flags=re.S)
assert "CROWN" not in s.replace("icr_crown", ""), [l for l in s.split("\n") if "CROWN" in l.replace("icr_crown", "")][:3]
# the wall's solid pads: at the fight's start (boarding = walk in from anywhere)
rep("        for (let j = 0; j < 52; j++) { const a = j * 360 / 52; PAD({ x: 101.8 * Math.sin(a * Math.PI / 180), y: 30, z: 101.8 * Math.cos(a * Math.PI / 180), ry: a, width: 12.8, height: 62, depth: 1.2 }, R.G); }\n", "")
rep("        R.n = n; R.ph = \"fight\";", "        for (let j = 0; j < 52; j++) { const a = j * 360 / 52; PAD({ x: 101.8 * Math.sin(a * Math.PI / 180), y: 30, z: 101.8 * Math.cos(a * Math.PI / 180), ry: a, width: 12.8, height: 62, depth: 1.2 }, R.G); }\n        R.n = n; R.ph = \"fight\";")
# the boss: the Root Guardian's parts
rep('model("icq_base", {}, B);', 'model("rg_base", { sx: RAID_AT.base_s, sy: RAID_AT.base_s, sz: RAID_AT.base_s }, B);')
rep('model("icq_body", { sx: BODY_S, sy: BODY_S, sz: BODY_S }, breathe);', 'model("rg_body", { sx: BODY_S, sy: BODY_S, sz: BODY_S }, breathe);')
rep('model("icq_hand", { sx: HAND_S * sg, sy: HAND_S, sz: HAND_S }, bob);', 'model("rg_fist", { sx: HAND_S * sg, sy: HAND_S, sz: HAND_S }, bob);')
rep('h = el("m-group", { x: sg * 8.8, y: 13, z: 3.2 }, B)', 'h = el("m-group", { x: sg * RAID_AT.hand[0], y: RAID_AT.hand[1], z: RAID_AT.hand[2] }, B)')
rep('home: [sg * 8.8, 13, 3.2]', 'home: [sg * RAID_AT.hand[0], RAID_AT.hand[1], RAID_AT.hand[2]]')
rep('const halo = el("m-group", { y: 11.6, z: -2.1 }, sway);', 'const halo = el("m-group", { y: RAID_AT.halo[0], z: RAID_AT.halo[1] }, sway);')
rep('y0 = (BODY_Y + 11.6 + rand(2, 5)) * BS', 'y0 = (BODY_Y + RAID_AT.halo[0] + rand(2, 5)) * BS')
# no song for now; no Great Hall rules tablets
rep('MUS = { on: true,', 'MUS = { on: false,')
rep('        if (b === "on" || b === "off") {', '        if (b === "on" && !RAID_AT.song) return "NO RAID SONG YET - IT GOES IN WHEN THE OWNER SENDS ONE";\n        if (b === "on" || b === "off") {')
rep('        if (want && !RULES && !R) { RULES = el("m-group", {}); [90, 270].forEach((a) => { const [x, z] = polar(a, 16); model("icr_rules", { x, y: 36.05, z, ry: a + 180 }, RULES); }); }',
    '        if (want && !RULES && !R) { RULES = el("m-group", { x: RAID_AT.c[0], y: RAID_AT.c[1], z: RAID_AT.c[2] }, STAGE); [90, 270].forEach((a) => { const [x, z] = polar(a, 16); model("icr_rules", { x, y: 0, z, ry: a + 180 }, RULES); }); }')
rep('"RULES TABLETS IN THE GREAT HALL "', '"RULES TABLETS ON THE CAVE FLOOR "')
# the closing of the module (the castle file had it after this block)
s = s.rstrip() + """
      return { cmd, rules, state: () => Object.assign({}, R ? (["won", "lost"].includes(R.ph) && LAST ? LAST : snapshot()) : LAST ? LAST : { ph: "idle" }, { diff: DIFF, sfx: SFX, rules: !!RULES, music: MUS.on, mvol: MUS.pct, ears: R && R.mus ? R.mus.ears.size : 0 }) };
    })();
"""
# --- the words players and the host read: the Root Guardian, tangled in roots, thorns
W = [("THE CRYSTAL EMPRESS", "THE ROOT GUARDIAN"), ("The Crystal Empress", "The Root Guardian"), ("Crystal Empress", "Root Guardian"), ("the Empress", "the Guardian"), ("THE EMPRESS", "THE GUARDIAN"), ("Empress", "Guardian"),
     ("ICE SPIKES", "THORNS"), ("ice spikes", "thorns"), ("SPIKES", "THORNS"), ("spikes", "thorns"), ("an ice lift", "a root lift"), ("ice lifts", "root lifts"), ("ICE LIFT", "ROOT LIFT"), ("ice lift", "root lift"),
     ("ICE WISPS", "SPIRIT WISPS"), ("ice wraiths", "spirit wisps"), ("FROZEN", "TANGLED"), ("frozen", "tangled"), ("FREEZE", "TANGLE"), ("Frozen", "Tangled"),
     ("SHE WINS", "THE ROOTS WIN"), ("SHE IS DEFEATED", "IT IS DEFEATED"), ("HER LIFE", "ITS LIFE"), ("HER ATTACKS", "ITS ATTACKS"), ("her life", "its life"), ("in front of her face", "in front of its face"),
     ("Great Hall", "cave"), ("THE CASTLE CLOSES", "THE ARENA CLOSES"), ("SHATTERED", "TORN OUT BY THE ROOTS"), ("frost", "blight"), ("FROST", "BLIGHT"), ("snowflake", "thorn mark"), ("ICE", "ROOT")]
def fix(m):
    t = m.group(0)
    if " " not in t: return t                       # identifiers ("spikes", "icr_...") stay as they are
    for a, b in W: t = t.replace(a, b)
    return t
s = re.sub(r'"(?:[^"\\\n]|\\.)*"', fix, s)
open("/home/claude/ng/scripts/raid_ng.js", "w").write(s)
print("raid_ng.js", len(s.splitlines()), "lines")
