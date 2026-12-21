// headless run of nightglyders2.html: build, branches light + sing, hearth, critters, elevator (lid, gates, panel), zones, Roost Rush
const { JSDOM } = require("jsdom");
const fs = require("fs");
let html = fs.readFileSync("/home/claude/ng/nightglyders2.html", "utf8");
html = html.replace("const GLYDE_MS = [11000, 19000], FIND_MS = [5200, 3200], EXIT_MS = 9000, CAP = 4;", "const GLYDE_MS = [1200, 1500], FIND_MS = [1500, 1200], EXIT_MS = 1500, CAP = 4;")
           .replace("phaseLater(2800, () => finish(", "phaseLater(300, () => finish(").replace("else phaseLater(3200, roundStart);", "else phaseLater(400, roundStart);")
           .replace("phaseLater(15000, () => { G.ph = \"idle\"", "phaseLater(1500, () => { G.ph = \"idle\"")
           .replace("const LIFT_SPEED = 9, DWELL = 7000;", "const LIFT_SPEED = 90, DWELL = 700;")
           .replace("const UP = 1500, HOLD = 4200, DOWN = 3600,", "const UP = 300, HOLD = 300, DOWN = 300,");
const dom = new JSDOM(html, { runScripts: "dangerously" });
const { window } = dom, doc = window.document;
const errors = [];
window.addEventListener("error", (e) => errors.push(e.message));
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const ev = (n, type, detail) => n.dispatchEvent(new window.CustomEvent(type, { detail }));
const acks = () => { const b = doc.getElementById("ng-remote"); const a = b.getAttribute("data-ack"); return a ? JSON.parse(a).l.map((x) => x.t) : []; };
const lastAck = () => acks().slice(-1)[0];
const cmd = (t, id) => ev(doc.querySelector("m-prompt"), "prompt", { value: "4593 " + t, connectionId: id === undefined ? 99 : id });
const all = (sel) => Array.from(doc.querySelectorAll(sel));
const srcIs = (m, n) => new RegExp("/" + n + "\\.glb").test(m.getAttribute("src") || "");
const check = (ok, msg) => { console.log((ok ? "PASS " : "FAIL ") + msg); if (!ok) process.exitCode = 1; };

(async () => {
  for (let i = 1; i <= 10; i++) ev(window, "connected", { connectionId: i });
  ev(window, "connected", { connectionId: 99 });
  cmd("remote", 99);
  cmd("build");
  check(/BUILT/.test(lastAck()), "build: " + lastAck());
  check(all("m-audio").some((a) => a.getAttribute("volume") !== "0"), "v11f: sound on by default");
  cmd("sound off"); check(/ALL SOUND OFF/.test(lastAck()) && all("m-audio").every((a) => a.getAttribute("volume") === "0"), "sound off from the remote mutes every loop");
  cmd("sound on"); cmd("sound ambience off"); check(/AMBIENCE OFF/.test(lastAck()) && all("m-audio").filter((a) => /ng_ambience/.test(a.getAttribute("src"))).every((a) => a.getAttribute("volume") === "0"), "one kind off (ambience): " + lastAck());
  cmd("sound ambience on");
  cmd("sky off"); check(/DAYLIGHT/.test(lastAck()) && !all("m-model").some((m) => srcIs(m, "ng_sky")), "sky off removes the night dome");
  cmd("sky on"); check(all("m-model").some((m) => srcIs(m, "ng_sky")), "sky on brings it back");
  const tags = new Set(all("*").map((n) => n.tagName.toLowerCase()));
  // v9: invisible boxes are allowed (solid floors/walls of the pod, click boxes) - nothing you can SEE is a primitive
  const seenCube = all("m-cube").filter((c) => c.getAttribute("visible") !== "false" && c.getAttribute("opacity") !== "0");
  check(!["m-cylinder", "m-sphere", "m-plane", "m-label"].some((t) => tags.has(t)) && !seenCube.length, "no visible primitives or text labels (" + all("m-cube").length + " invisible boxes)");
  const models = all("m-model"), srcs = new Set(models.map((m) => m.getAttribute("src").replace(/^.*\/|\.glb\.gz.*$|\?.*$/g, "")));
  console.log("  elements:", doc.querySelectorAll("*").length, " models:", models.length, " unique model files:", srcs.size,
    " colliders:", all("[collide=true]").length, " anims:", all("m-attr-anim").length, " audio:", all("m-audio").length);
  const packed = new Set(fs.readdirSync("/home/claude/ng/out2").map((f) => f.replace(/\.glb\.gz$/, "")));
  const missing = Array.from(srcs).filter((s) => !packed.has(s));
  check(!missing.length, "every model file is packed " + missing.join(","));
  const probe = doc.querySelector("m-position-probe");
  const pos = (id, x, y, z) => ev(probe, "positionmove", { connectionId: id, elementRelative: { position: { x, y, z } } });
  // ---- branches
  const limbCols = all("m-model[collide=true]").filter((m) => srcIs(m, "limb_long_col") || srcIs(m, "limb_long_c_col"));
  check(limbCols.length === 24, "touchable branches: " + limbCols.length);
  pos(1, 0, 20, 120);
  ev(limbCols[0], "collisionstart", { connectionId: 1, position: { x: 0, y: 0, z: 0 } });
  await sleep(60);
  check(all("m-model").filter((m) => srcIs(m, "limb_long_lit")).length === 1, "touching a branch lights it");
  check(all("m-audio").some((m) => /ng_note\d+\.mp3/.test(m.getAttribute("src"))), "and plays a note");
  check(all("m-model").filter((m) => srcIs(m, "glow_moth")).length > 14, "and moths fly up");
  ev(limbCols[0], "collisionend", { connectionId: 1 });
  // ---- a hearth makes the tree sing
  const hearths = all("m-model").filter((m) => srcIs(m, "hearth"));
  ev(hearths[0], "click", { connectionId: 3 }); await sleep(5500);
  check(all("m-model").filter((m) => (srcIs(m, "limb_long_lit") || srcIs(m, "limb_long_c_lit")) && m.parentNode.getAttribute("sx") !== "0.002").length === 24, "hearth click: all 24 branches lit (" + hearths.length + " hearths)");
  // ---- critter hop
  const crit = all("m-model").filter((m) => srcIs(m, "bark_critter"));
  ev(crit[0], "click", { connectionId: 4 }); await sleep(50);
  check(all("m-attr-anim").some((a) => a.getAttribute("attr") === "y" && a.parentNode === crit[0].parentNode.parentNode), "critter hops (" + crit.length + " critters)");
  // ---- the elevator: parked at the Root Hall, lid open; call it to the village with the village lantern
  const T = window.__NG_TEST;
  const pod = all("m-model").find((m) => srcIs(m, "elevator_pod_e")).parentNode.parentNode;
  const lanterns = all("m-model").filter((m) => srcIs(m, "seed_lantern") && m.parentNode.parentNode && m.getAttribute("sx") === "2");
  console.log("  call lanterns:", lanterns.length);
  const gates = all("m-model[collide=true]").filter((m) => srcIs(m, "own_pad_col") && m.getAttribute("rx") === "-90");
  check(gates.length === 2, "landing shields: " + gates.length + " at y " + gates.map((g) => g.getAttribute("y")).join(","));
  const vil = lanterns.find((m) => +m.parentNode.getAttribute("y") > 150); ev(vil.parentNode.querySelector("m-cube"), "click", { connectionId: 2 });
  await sleep(1300);
  let a = Array.from(pod.children).find((c) => c.tagName.toLowerCase() === "m-attr-anim" && c.getAttribute("attr") === "y");
  check(a && Math.abs(+a.getAttribute("end") - (159.52 - 1.13)) < 0.2, "pod rides to the village: " + (a && a.getAttribute("start") + " -> " + a.getAttribute("end")));
  await sleep(3800);
  check(gates.some((g) => +g.getAttribute("y") < -100), "village shield drops when the pod arrives");
  // ride down to the cave from the panel inside the pod (click the word)
  const word = all("m-model").find((m) => srcIs(m, "wd_cave") && m.parentNode.parentNode === pod.firstElementChild);
  check(!!word, "panel word inside the pod");
  ev(word.nextElementSibling, "click", { connectionId: 2 }); await sleep(7000);
  a = Array.from(pod.children).filter((c) => c.tagName.toLowerCase() === "m-attr-anim" && c.getAttribute("attr") === "y").slice(-1)[0];
  check(a && +a.getAttribute("end") < -80, "pod rides to the cave: -> " + (a && a.getAttribute("end")));
  // ---- zones: player 4 inside the trunk, 5 in the cave, 6 on the island
  pos(4, 5, 82, 10); pos(5, 0, -100, 30); pos(6, 50, 0.5, 200); await sleep(1200);
  console.log("  zone groups visible-to:", Array.from(doc.querySelectorAll("m-group[visible-to]")).map((z) => z.getAttribute("visible-to")).join(" | "));
  // ---- v11: the treehouse, the climb, the updraft
  check(["own_treehouse", "own_crown", "own_climb", "own_sinkhole", "own_sky_gold", "wd_title"].every((n) => all("m-model").some((m) => srcIs(m, n))), "treehouse, crown floor, climb, sinkhole, golden sky and sign are in the world");
  // v11h: the Glowcap Trail, enterable pod houses, the Moth Ride, the front door roots, zones off by default
  { const n = (f) => all("m-model").filter((m) => srcIs(m, f)).length;
    check(n("own_trail") === 1 && n("own_trail_col") === 1 && n("wd_glowcap") === 2, "Glowcap Trail: one merged model + one solid + 2 signs (" + n("own_trail") + "/" + n("own_trail_col") + "/" + n("wd_glowcap") + ")");
    check(n("own_pod_shell") === 18 && n("own_pod_in") === 18 && n("own_pod_col") === 18 && n("pod_house") === 0, "18 enterable pod houses (shell + room + solid), no old pods");
    check(n("own_moth_landing") === 1 && n("glow_moth_teal") >= 1 && n("wd_mothride") === 3, "Moth Ride: landing mushroom, the moth, 3 signs");
    check(n("own_gatefacade") === 1 && n("own_gatefacade_col") === 1, "front door: root facade + solid");
    check(n("shelf_fungus") === 8, "the trunk's shelf fungi are gone (only the 8 in the cave): " + n("shelf_fungus"));
    const zr = Array.from(doc.querySelectorAll("m-group[visible-to]")).length;
    cmd("zones on"); await sleep(400); const zon = Array.from(doc.querySelectorAll("m-group[visible-to]")).length;
    cmd("zones off"); await sleep(400); const zoff = Array.from(doc.querySelectorAll("m-group[visible-to]")).length;
    check(zon > zoff && zoff === zr, "zones: off by default, the remote's switch turns them on and off (" + zr + " -> " + zon + " -> " + zoff + ")"); }
  // v11e: BOUNCE MUSHROOMS on the Hearth + Village decks
  { const B = JSON.parse(html.match(/"BNC":\s*(\{.*?"sign_secret":\s*\[[^\]]*\]\})/)[1]);
    const n = (f) => all("m-model").filter((m) => srcIs(m, f)).length;
    check(n("own_btower_v") === 1 && n("own_btower_t") === 1 && n("own_bsh_cap_v") === 2 && n("own_bsh_cap_t") === 2 && n("own_bseed") === 2 && n("wd_bounce") === 2 && n("wd_secret") === 2,
      "bounce mushroom towers, 4 bounce caps, 2 glow seeds, signs");
    const capM = all("m-model").find((m) => srcIs(m, "own_bsh_cap_v")), cap = capM.parentElement.parentElement.parentElement;
    const pads = Array.from(cap.children).filter((c) => c.tagName.toLowerCase() === "m-cube");
    const ys = () => Array.from(cap.querySelectorAll(":scope > m-attr-anim")).filter((x) => x.getAttribute("attr") === "y").map((x) => +x.getAttribute("end"));
    check(pads.length === 2 && pads.every((p) => p.getAttribute("collide") === "true") && +cap.getAttribute("y") === B.cap_top, "a bounce cap rests at " + B.cap_top + " on 2 solid pads");
    ev(pads[0], "collisionstart", { connectionId: 41 }); await sleep(400);
    const up = ys(); check(up.some((v) => Math.abs(v - (B.cap_top + B.H)) < 0.01), "hop on: the cap springs up to " + (B.cap_top + B.H) + " (" + up + ")");
    ev(pads[1], "collisionstart", { connectionId: 42 }); await sleep(50);
    check(ys().length <= 1, "a second touch while it is up does nothing");
    await sleep(1300);
    check(Math.abs(+cap.getAttribute("y") - B.cap_top) < 0.01, "...and sinks back down (" + cap.getAttribute("y") + ")");
    ev(pads[0], "collisionstart", { connectionId: 41 }); await sleep(400);
    check(ys().some((v) => Math.abs(v - (B.cap_top + B.H)) < 0.01), "and bounces again afterwards");
    pos(41, -67, 98, -47);
    const seedP = all("m-model").find((m) => srcIs(m, "own_bseed")).parentElement.parentElement.parentElement.querySelector(":scope > m-cube");
    ev(seedP, "collisionstart", { connectionId: 41 }); await sleep(300);
    const found = all("m-model").filter((m) => srcIs(m, "wd_found"));
    check(found.length === 1 && found[0].closest("[visible-to]").getAttribute("visible-to") === "41", "touch the glow seed: 'You found it!' over your head, only you see it"); }
  // v11c: wayfinding words + the furniture, only in the treehouse zone
  { const inT = (m) => { let e = m; while (e && e !== doc.body) { if (e.getAttribute && e.getAttribute("visible-to") !== null && e.querySelector("m-model[src*='own_sky_gold']")) return true; e = e.parentElement; } return false; };
    const w = ["wd_lookout", "wd_down", "wd_balcony", "wd_lift"].map((n) => all("m-model").filter((m) => srcIs(m, n)));
    check(w.every((a) => a.length > 0), "treehouse wayfinding signs (lookout / down / balcony x" + w[2].length + " / lift) - v11f: shown to everyone");
    const pr = all("m-model").filter((m) => /own_th_(bed|table|fireplace|shelf)/.test(m.getAttribute("src") || ""));
    check(pr.length > 10, "treehouse furniture (" + pr.length + " beds / tables / fireplaces / shelves) - v11f: shown to everyone"); }
  check(!all("m-model").some((m) => srcIs(m, "great_hall") && +((m.parentNode.getAttribute("y")) || m.getAttribute("y") || 0) > 200), "the old crown Lodge is gone");
  { const sky = all("m-model").find((m) => srcIs(m, "own_sky_gold")); const zone = sky.parentNode.parentNode;
    pos(7, 2, 262, 12); await sleep(1300);
    check(zone.getAttribute("visible-to") === "7", "golden sky only for players up in the treehouse (" + zone.getAttribute("visible-to") + ")"); }
  { const moths = all("m-model").filter((m) => srcIs(m, "glow_moth") && m.getAttribute("sx") === "5.5");
    check(moths.length >= 14, "riding moths: " + moths.length + " (10 circling + 3 climb + 1 updraft)");
    await sleep(7000);
    const movers = moths.filter((m) => { const g = m.parentNode.parentNode.parentNode; return Array.from(g.children).some((c) => c.tagName.toLowerCase() === "m-attr-anim" && c.getAttribute("attr") === "y" && c.getAttribute("loop") === "false"); });
    check(movers.length >= 4, "moth lifts are moving (" + movers.length + ")"); }
  { const door = all("m-model").find((m) => srcIs(m, "own_th_door"));
    check(!!door, "treehouse lift door");
    cmd("lift crown"); let ok = false;
    for (let t = 0; t < 120 && !ok; t++) { await sleep(100); ok = Array.from(door.parentNode.children).some((c) => c.tagName.toLowerCase() === "m-attr-anim" && c.getAttribute("attr") === "y" && +c.getAttribute("end") > 4); }
    const pa = Array.from(pod.children).filter((c) => c.tagName.toLowerCase() === "m-attr-anim" && c.getAttribute("attr") === "y").slice(-1)[0];
    check(ok && pa && Math.abs(+pa.getAttribute("end") - (239.28 - 1.13)) < 0.2, "pod rides up to the treehouse and its door rises (" + (pa && pa.getAttribute("end")) + ")");
    cmd("lift cave"); await sleep(6000); }
  // ---- ROOST RUSH: 8 players on the lily pads in all four quarters
  const AC = [0, 55], CF = -85;
  // v10: pads alone (no positions): standing on a crew pad's join box opens crews and picks that crew
  { const crewBox = (c) => { const m = all("m-model").find((x) => new RegExp("own_pad_" + c + "\\.").test(x.getAttribute("src") || ""));
      return m.parentNode.querySelector("m-group > m-cube[collide=true]"); };
    ["red", "teal", "mustard", "cream"].forEach((c, i) => { const b = crewBox(c); check(!!b, "join box on " + c); ev(b, "collisionstart", { connectionId: 50 + i }); });
    check(/CREWS OPEN/.test(acks().join("\n")), "standing on a pad opens crews");
    for (let t = 0; t < 4; t++) { await sleep(300); ["red", "teal", "mustard", "cream"].forEach((c, i) => ev(crewBox(c), "collisionmove", { connectionId: 50 + i })); }
    cmd("start"); check(/RED [1-9].*TEAL [1-9].*MUSTARD [1-9].*CREAM [1-9]/.test(lastAck()), lastAck());
    cmd("stop"); ["red", "teal", "mustard", "cream"].forEach((c, i) => ev(crewBox(c), "collisionend", { connectionId: 50 + i })); await sleep(200); }
  // v10: the lift's call pads - pod at the cave, step on the village call pad -> it comes up
  { const calls = all("m-model").filter((m) => /wd_call/.test(m.getAttribute("src") || ""));
    check(calls.length === 5, "5 call signs");
    const steps = all("m-cube").filter((c) => c.getAttribute("collide") === "true" && c.getAttribute("collision-interval") === "90" && c.parentNode.querySelector("m-cube[opacity='0']"));
    check(steps.length === 5, "5 call pads (" + steps.length + ")");
    // which pad is which floor: by height (cave, roots, hearth, village)
    const byY = steps.slice().sort((p, q) => +p.parentNode.getAttribute("y") - +q.parentNode.getAttribute("y"));
    ev(byY[3], "collisionstart", { connectionId: 77 });
    const lastY = () => Array.from(pod.children).filter((c) => c.tagName.toLowerCase() === "m-attr-anim" && c.getAttribute("attr") === "y").slice(-1)[0];
    let ya = null; for (let t = 0; t < 100; t++) { await sleep(100); ya = lastY(); if (ya && +ya.getAttribute("end") > 150) break; }
    check(ya && Math.abs(+ya.getAttribute("end") - (159.52 - 1.13)) < 0.2, "stepping on the village call pad brings the pod up: -> " + (ya && ya.getAttribute("end")));
    await sleep(6000);
    const n0 = Array.from(pod.children).filter((c) => c.tagName.toLowerCase() === "m-attr-anim" && c.getAttribute("attr") === "y").length;
    for (let t = 0; t < 5; t++) { ev(byY[3], "collisionmove", { connectionId: 77 }); await sleep(100); }
    const n1 = Array.from(pod.children).filter((c) => c.tagName.toLowerCase() === "m-attr-anim" && c.getAttribute("attr") === "y").length;
    check(n1 === n0, "standing on the call pad while the pod is here does nothing (" + n0 + " -> " + n1 + ")"); }
  cmd("play"); check(/CREWS OPEN/.test(lastAck()), "play: crews open");
  const spots = [[-15, 10], [-12, 14], [15, 10], [12, 16], [-14, -12], [-10, -16], [14, -12], [11, -17]].map(([x, z]) => [AC[0] + x, AC[1] + z]);
  spots.forEach(([x, z], i) => pos(i + 1, x, CF + 0.9, z));
  await sleep(300);
  console.log("  crew moths:", all("m-model").filter((m) => /glow_moth_/.test(m.getAttribute("src"))).map((m) => m.getAttribute("src").match(/glow_moth_(\w+)/)[1]).join(","));
  cmd("start"); console.log("  " + lastAck());
  // v10 seats: round 1 (8 up): 6 seats on 2 roosts (3 + 3). Players 1-5 pile onto roost A, 6 onto roost B, 7 + 8 nowhere.
  // -> A seats only its first 3 and goes dark; safe = 1,2,3,6 (4), out = 4,5,7,8.  Then the survivors keep roosting.
  const litGroups = () => Array.from(new Set(all("m-model").filter((m) => srcIs(m, "own_perch_lit") || srcIs(m, "own_perch")).filter((m) => m.parentNode.querySelector("m-group > m-cube")).map((m) => m.parentNode)));
  const boxOf = (g) => g.querySelector("m-group > m-cube[collide=true]");
  let rounds = 0, darkSeen = false, r1 = null;
  for (let step = 0; step < 600 && rounds < 12; step++) {
    await sleep(100);
    spots.forEach(([x, z], i) => pos(i + 1, x, CF + 0.9, z));
    if (/ROOST RUSH RESULT/.test(acks().join("\n"))) break;
    let lit = litGroups();
    if (lit.length && !lit[0]._done) {
      await sleep(400); lit = litGroups();
      lit.forEach((g) => (g._done = true)); rounds++;
      const alive = JSON.parse(doc.getElementById("ng-remote").getAttribute("data-game")).up;
      if (rounds === 1) {
        check(lit.length === 2, "round 1: 8 up -> 2 roosts (" + lit.length + ")");
        for (const id of [1, 2, 3, 4, 5]) { ev(boxOf(lit[0]), "collisionstart", { connectionId: id }); await sleep(20); }
        darkSeen = lit[0].querySelector("m-model[src*='own_perch.glb']") !== null || Array.from(lit[0].children).some((m) => srcIs(m, "own_perch") && !srcIs(m, "own_perch_lit") && m.getAttribute("visible") !== "false");
        ev(boxOf(lit[1]), "collisionstart", { connectionId: 6 });
        check(darkSeen, "roost A goes dark once its 3 seats are taken");
      } else {
        // everyone still up lands on the first roost (more than its seats if possible)
        for (const id of [1, 2, 3, 4, 5, 6, 7, 8]) { ev(boxOf(lit[0]), "collisionstart", { connectionId: id }); await sleep(10); }
      }
      console.log("  round " + rounds + ": " + lit.length + " lit roosts, " + alive + " up");
    }
    const d = acks().filter((t) => /DROP! ROUND 1:/.test(t))[0]; if (d && !r1) { r1 = d; check(/4 SAFE, 4 OUT/.test(d), "round 1 seats: " + d); }
  }
  await sleep(500);
  acks().filter((t) => /DROP|RESULT|ROUND/.test(t)).forEach((t) => console.log("  > " + t));
  const out = JSON.parse(doc.getElementById("ng-remote").getAttribute("data-out") || "{\"l\":[]}").l;
  check(out.some((m) => m.type === "result" && m.game === "roostrush"), "result emitted: " + JSON.stringify(out.slice(-1)[0] && out.slice(-1)[0].rank));
  const g = JSON.parse(doc.getElementById("ng-remote").getAttribute("data-game"));
  check(!g.err, "no script error (" + (g.err || "none") + ")");
  check(errors.length === 0, "no window errors " + errors.join("; "));
  // ---- solo: one player keeps playing round after round until they miss a roost (no instant "win")
  await sleep(16000);
  cmd("stop"); await sleep(200);
  { const b = (c) => { const m = all("m-model").find((x) => new RegExp("own_pad_" + c + "\\.").test(x.getAttribute("src") || "")); return m.parentNode.querySelector("m-group > m-cube[collide=true]"); };
    ev(b("teal"), "collisionstart", { connectionId: 9 }); await sleep(200);
    cmd("start"); check(/START - .*TEAL 1/.test(lastAck()), "solo start: " + lastAck());
    let survived = 0, wasLit = false; const nRes = acks().filter((t) => /ROOST RUSH RESULT/.test(t)).length;
    for (let step = 0; step < 600; step++) {
      await sleep(100);
      if (acks().filter((t) => /ROOST RUSH RESULT/.test(t)).length > nRes) break;
      const lit = litGroups();
      if (lit.length && !wasLit) { await sleep(300); survived++; if (survived < 3) ev(boxOf(lit[0]), "collisionstart", { connectionId: 9 }); }
      wasLit = lit.length > 0;
    }
    const res = acks().filter((t) => /RESULT/.test(t)).slice(-1)[0] || "";
    check(/TEAL 0 UP \/ 2 PTS/.test(res) && /EVERYONE DROPPED/.test(res), "solo: kept playing, scored 2 rounds, out when they missed (" + res + ")"); }
  cmd("lift roots"); check(/ELEVATOR CALLED/.test(lastAck()), lastAck());
  cmd("lite on"); check(/LITE MODE ON/.test(lastAck()), "lite on");
  cmd("pads"); check(/COLLIDERS SHOWN/.test(lastAck()), "pads");
  cmd("unbuild"); check(/FOLDED/.test(lastAck()), "unbuild");
  cmd("build"); check(/BUILT/.test(lastAck()), "rebuild");
  setTimeout(() => process.exit(), 100);
})();
