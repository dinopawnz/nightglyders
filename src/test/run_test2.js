// headless run of nightglyders2.html: build, branches light + sing, hearth, critters, elevator (lid, gates, panel), zones, Roost Rush
const { JSDOM } = require("jsdom");
const fs = require("fs");
let html = fs.readFileSync("/home/claude/ng/nightglyders2.html", "utf8");
html = html.replace("const GLYDE_MS = [11000, 19000], FIND_MS = [5200, 3200], EXIT_MS = 9000, CAP = 4;", "const GLYDE_MS = [1200, 1500], FIND_MS = [1500, 1200], EXIT_MS = 1500, CAP = 4;")
           .replace("phaseLater(2800, () => finish(", "phaseLater(300, () => finish(").replace("else phaseLater(3200, roundStart);", "else phaseLater(400, roundStart);")
           .replace("phaseLater(15000, () => { G.ph = \"idle\"", "phaseLater(1500, () => { G.ph = \"idle\"")
           .replace("const LIFT_SPEED = 9, DWELL = 7000;", "const LIFT_SPEED = 90, DWELL = 700;");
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
  check(all("m-model").filter((m) => srcIs(m, "limb_long_lit") || srcIs(m, "limb_long_c_lit")).length === 24, "hearth click: all 24 branches lit (" + hearths.length + " hearths)");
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
  // ---- ROOST RUSH: 8 players on the lily pads in all four quarters
  const AC = [0, 55], CF = -85;
  cmd("play"); check(/CREWS OPEN/.test(lastAck()), "play: crews open");
  const spots = [[-15, 10], [-12, 14], [15, 10], [12, 16], [-14, -12], [-10, -16], [14, -12], [11, -17]].map(([x, z]) => [AC[0] + x, AC[1] + z]);
  spots.forEach(([x, z], i) => pos(i + 1, x, CF + 0.9, z));
  await sleep(300);
  console.log("  crew moths:", all("m-model").filter((m) => /glow_moth_/.test(m.getAttribute("src"))).map((m) => m.getAttribute("src").match(/glow_moth_(\w+)/)[1]).join(","));
  cmd("start"); console.log("  " + lastAck());
  let rounds = 0;
  for (let step = 0; step < 400 && rounds < 12; step++) {
    await sleep(100);
    spots.forEach(([x, z], i) => pos(i + 1, x, CF + 0.9, z));
    if (/ROOST RUSH RESULT/.test(acks().join("\n"))) break;
    const lit = all("m-model").filter((m) => srcIs(m, "own_perch_lit")).map((m) => m.parentNode);
    if (lit.length && !lit[0]._done) {
      lit.forEach((g) => (g._done = true)); rounds++;
      const pad = lit[0].querySelector("m-model[collide=true]");
      const ids = rounds === 1 ? [1, 3, 5, 6, 7] : [1, 5];
      ids.forEach((id) => ev(pad, "collisionstart", { connectionId: id, position: { x: 0, y: 4.1, z: 0 } }));
      ev(pad, "collisionstart", { connectionId: 8, position: { x: 0, y: 1.0, z: 0 } });   // touching the stalk does not count
      console.log("  round " + rounds + ": " + lit.length + " lit roosts, roosting " + ids.join(","));
    }
  }
  await sleep(500);
  acks().filter((t) => /DROP|RESULT|ROUND/.test(t)).forEach((t) => console.log("  > " + t));
  const out = JSON.parse(doc.getElementById("ng-remote").getAttribute("data-out") || "{\"l\":[]}").l;
  check(out.some((m) => m.type === "result" && m.game === "roostrush"), "result emitted: " + JSON.stringify(out.slice(-1)[0] && out.slice(-1)[0].rank));
  const g = JSON.parse(doc.getElementById("ng-remote").getAttribute("data-game"));
  check(!g.err, "no script error (" + (g.err || "none") + ")");
  check(errors.length === 0, "no window errors " + errors.join("; "));
  cmd("lift roots"); check(/ELEVATOR CALLED/.test(lastAck()), lastAck());
  cmd("lite on"); check(/LITE MODE ON/.test(lastAck()), "lite on");
  cmd("pads"); check(/COLLIDERS SHOWN/.test(lastAck()), "pads");
  cmd("unbuild"); check(/FOLDED/.test(lastAck()), "unbuild");
  cmd("build"); check(/BUILT/.test(lastAck()), "rebuild");
  setTimeout(() => process.exit(), 100);
})();
