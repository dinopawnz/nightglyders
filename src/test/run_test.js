// headless run of nightglyders.html: build, players, elevator, branches, bells, eggs, a full Roost Rush game
const { JSDOM } = require("/home/claude/ng/node_modules/jsdom");
const fs = require("fs");
let html = fs.readFileSync("/home/claude/ng/nightglyders.html", "utf8");
// speed the game up for the test
html = html.replace("const GLYDE_MS = [11000, 19000], FIND_MS = [5200, 3200], EXIT_MS = 9000, CAP = 4;", "const GLYDE_MS = [1200, 1500], FIND_MS = [1500, 1200], EXIT_MS = 1500, CAP = 4;")
           .replace("phaseLater(2800, () => finish(", "phaseLater(300, () => finish(").replace("else phaseLater(3200, roundStart);", "else phaseLater(400, roundStart);")
           .replace("phaseLater(15000, () => { G.ph = \"idle\"", "phaseLater(1500, () => { G.ph = \"idle\"");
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
const check = (ok, msg) => { console.log((ok ? "PASS " : "FAIL ") + msg); if (!ok) process.exitCode = 1; };

(async () => {
  for (let i = 1; i <= 10; i++) ev(window, "connected", { connectionId: i });
  ev(window, "connected", { connectionId: 99 });
  cmd("remote", 99);
  cmd("build");
  check(/BUILT/.test(lastAck()), "build: " + lastAck());
  const models = all("m-model"), srcs = new Set(models.map((m) => m.getAttribute("src").replace(/^.*\/|\.glb\.gz.*$|\?.*$/g, "")));
  console.log("  elements:", doc.querySelectorAll("*").length, " models:", models.length, " unique model files:", srcs.size,
    " colliders:", all("[collide=true]").length, " anims:", all("m-attr-anim").length, " audio:", all("m-audio").length);
  fs.writeFileSync("/home/claude/ng/test/used_models.json", JSON.stringify(Array.from(srcs).sort()));
  const probe = doc.querySelector("m-position-probe");
  const pos = (id, x, y, z) => ev(probe, "positionmove", { connectionId: id, elementRelative: { position: { x, y, z } } });
  // ---- branch landing
  const pads = all("m-cube[collide=true]").filter((c) => c.getAttribute("depth") && +c.getAttribute("width") === 3.8 && c.parentNode.getAttribute("ry") !== null);
  check(pads.length === 104, "branch footholds: " + pads.length);
  ev(pads[0], "collisionstart", { connectionId: 1, position: { x: 0, y: 0, z: 0 } });
  await sleep(50);
  check(all("m-model").some((m) => /ng_lit_b1\./.test(m.getAttribute("src"))), "landing on b1 lights it");
  check(all("m-audio").some((m) => /ng_note1\.mp3/.test(m.getAttribute("src"))), "landing on b1 plays note 1");
  ev(pads[0], "collisionend", { connectionId: 1 });
  // ---- the tree sings (host show)
  cmd("show"); await sleep(4000);
  check(all("m-model").filter((m) => /ng_lit_b/.test(m.getAttribute("src"))).length === 13, "show: all 13 branches lit (" + lastAck() + ")");
  // ---- the elevator: call it to the crown from the crown post (6th post)
  const posts = all("m-model").filter((m) => /ng_callpost\./.test(m.getAttribute("src"))).map((m) => m.parentNode);
  check(posts.length === 6, "call posts: " + posts.length);
  const pod = all("m-model").find((m) => /ng_pod\./.test(m.getAttribute("src"))).parentNode;
  ev(posts[5].querySelector("m-cube"), "click", { connectionId: 2 });
  await sleep(1400);
  const a = Array.from(pod.children).find((c) => c.tagName.toLowerCase() === "m-attr-anim" && c.getAttribute("attr") === "y");
  check(a && +a.getAttribute("end") === 168, "pod glides to the crown: " + (a && a.getAttribute("start") + " -> " + a.getAttribute("end") + " in " + a.getAttribute("duration") + " ms"));
  // ---- a moon bell + an egg
  const bellHits = all("m-model").filter((m) => /ng_bell\./.test(m.getAttribute("src"))).map((m) => m.parentNode.querySelector("m-cube"));
  check(bellHits.length === 4, "moon bells: " + bellHits.length);
  const eggHits = all("m-model").filter((m) => /ng_egg\./.test(m.getAttribute("src"))).map((m) => m.parentNode.parentNode.querySelector("m-cube"));
  ev(eggHits[0], "click", { connectionId: 3 }); await sleep(100);
  check(all("m-model").some((m) => /ng_egg_lit/.test(m.getAttribute("src"))), "egg click glows (" + eggHits.length + " eggs)");
  // ---- zones: player 4 inside the trunk, 5 in the cave
  pos(4, 3, 41, 6); pos(5, 20, -45, 0); pos(6, 50, 0.5, 30); await sleep(1200);
  const zr = doc.querySelectorAll("m-group[visible-to]");
  console.log("  zone groups visible-to:", Array.from(zr).map((z) => z.getAttribute("visible-to")).join(" | "));
  // ---- ROOST RUSH: 8 players on the arena in all four quarters
  cmd("play"); check(/CREWS OPEN/.test(lastAck()), "play: crews open");
  const spots = [[-15, 10], [-12, 14], [15, 10], [12, 16], [-14, -12], [-10, -16], [14, -12], [11, -17]];
  spots.forEach(([x, z], i) => pos(i + 1, x, -46 + 0.9, z));
  await sleep(300);
  console.log("  crew rings:", all("m-model").filter((m) => /ng_mark_/.test(m.getAttribute("src"))).map((m) => m.getAttribute("src").match(/ng_mark_(\w+)/)[1]).join(","));
  cmd("start"); console.log("  " + lastAck());
  let rounds = 0;
  for (let step = 0; step < 400 && rounds < 12; step++) {
    await sleep(100);
    spots.forEach(([x, z], i) => pos(i + 1, x, -46 + 0.9, z));
    const s = acks().join("\n");
    if (/ROOST RUSH RESULT/.test(s)) break;
    // in the find phase: send the first two "in" players of each crew onto lit roosts
    const lit = all("m-model").filter((m) => /ng_perch_lit/.test(m.getAttribute("src"))).map((m) => m.parentNode);
    if (lit.length && !lit[0]._done) {
      lit.forEach((g) => (g._done = true)); rounds++;
      const pad = lit[0].querySelector("m-cylinder");
      // round 1: players 1,3,5,6,7 roost (crew teal loses one, red loses one); later: only 1 + 5 (red + mustard)
      const ids = rounds === 1 ? [1, 3, 5, 6, 7] : [1, 5];
      ids.forEach((id) => ev(pad, "collisionstart", { connectionId: id }));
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
  cmd("lite on"); check(/LITE MODE ON/.test(lastAck()), "lite on");
  cmd("unbuild"); check(/FOLDED/.test(lastAck()), "unbuild");
  cmd("build"); check(/BUILT/.test(lastAck()), "rebuild");
  setTimeout(() => process.exit(), 100);
})();
