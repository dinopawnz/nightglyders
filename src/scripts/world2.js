  function buildWorld() {
    const STAGE = el("m-group", {});
    const LIVE = el("m-group", {}, STAGE);              // FX: moth bursts, signs, crew moths
    LIVE_FX = () => LIVE;
    const A = D.A, CF = A.cf, AC = A.c;
    const LITE_SET = [];
    const F = (i) => D.F[i];

    // ---------------------------------------------------------------- zones (frame rate): the rooms inside the trunk and the cave
    // are only sent to the players who are there (players we haven't placed yet see everything)
    const ZONES = { r: el("m-group", {}, STAGE), c: el("m-group", {}, STAGE) };
    const ZSET = { r: new Set(), c: new Set() };
    const ZKNOWN = new Set();
    function zoneOf(p) { const rr = Math.hypot(p.x, p.z); return { r: rr < 44 && p.y > -6 && p.y < 230, c: p.y < -14 }; }
    function zonePaint() {
      ["r", "c"].forEach((k) => { const ids = []; ONLINE.forEach((id) => { if (!ZKNOWN.has(id) || ZSET[k].has(id)) ids.push(id); });
        const v = ids.length ? ids.join(" ") : "-1"; if (ZONES[k].getAttribute("visible-to") !== v) ZONES[k].setAttribute("visible-to", v); });
    }
    const zoneGroup = (z) => (z === 1 ? ZONES.r : z === 2 ? ZONES.c : STAGE);

    // ---------------------------------------------------------------- THE SKY (only at the "here" spot - the show has its own)
    const SKY = el("m-group", {}, STAGE);
    { const s = el("m-group", {}, SKY); anim(s, "ry", 0, 360, 2400000); model("ng_sky", S3(900), s);
      const [mx, mz] = polar(-30, 640); model("ng_moon", Object.assign({ x: mx, y: 430, z: mz }, S3(40)), SKY); }
    function skyFits() { if (YARD_SPOT === "show") { if (SKY.parentNode) SKY.remove(); } else if (!SKY.parentNode) STAGE.appendChild(SKY); }
    skyFits();

    // ---------------------------------------------------------------- placing a piece: lv = 9 numbers (x y z rx ry rz sx sy sz) per level
    const KEYS = ["x", "y", "z", "rx", "ry", "rz", "sx", "sy", "sz"];
    const lvAttrs = (lv, o) => { const a = {}; KEYS.forEach((k, i) => { const v = lv[o + i]; if ((i < 6 && v !== 0) || (i >= 6 && v !== 1)) a[k] = v; }); return a; };
    function seat(lv, parent) {                     // outer levels become groups; returns [parent for the model, the model's own attrs]
      let g = parent; const n = lv.length / 9;
      for (let k = 0; k < n - 1; k++) g = el("m-group", lvAttrs(lv, k * 9), g);
      return [g, lvAttrs(lv, (n - 1) * 9)];
    }

    // ---------------------------------------------------------------- THE STATIC WORLD (models + their invisible model colliders)
    D.S.forEach(([fi, z, lv, ci]) => {
      const [g, a] = seat(lv, zoneGroup(z));
      model(F(fi), a, g);
      if (ci >= 0) colModel(F(ci), a, z === 0 ? g : seat(lv, STAGE)[0]);
    });
    // the trunk's own solid layer (bark shell, hollow wall, doorway tunnels, crown floor) - one clean shape, world space
    (D.CO || []).forEach((ci) => colModel(F(ci), {}, STAGE));
    // the title over the lantern path
    { const g = el("m-group", D.title, STAGE), b = el("m-group", {}, g); anim(b, "y", -1.2, 1.2, 6400, { pingPong: true, easing: "easeInOutSine" }); model("wd_title", S3(D.title.s), b); }

    // ---------------------------------------------------------------- AMBIENCE: night sounds, moths circling the tree, swaying pods
    const AMB = el("m-group", {}, STAGE);
    D.AMB.forEach(([x, y, z]) => loopSound("ng_ambience.mp3", x, y, z, 0.35, AMB_MS, AMB));
    D.M.forEach(([a0, r, y, per, s], k) => {
      const orb = el("m-group", { y, ry: a0 }, STAGE), sp = el("m-group", {}, orb); anim(sp, "ry", 0, k % 2 ? 360 : -360, per * 1000, { delay: k * 1700 });
      const m = el("m-group", { z: r, ry: k % 2 ? 90 : -90 }, sp), bob = el("m-group", {}, m);
      anim(bob, "y", -3, 3, 4200 + k * 330, { pingPong: true, easing: "easeInOutSine" });
      const bank = el("m-group", {}, bob); anim(bank, "rz", -14, 14, 2600 + k * 170, { pingPong: true, easing: "easeInOutSine" });
      model("glow_moth", S3(s), bank); LITE_SET.push(orb);
    });
    D.POD.forEach(([lv]) => {
      const [g, a] = seat(lv, STAGE); const top = el("m-group", { x: a.x || 0, y: a.y || 0, z: a.z || 0 }, g);
      const sw = el("m-group", {}, top); anim(sw, "rz", -2.2, 2.2, 5200 + rnd() * 2600, { pingPong: true, easing: "easeInOutSine", delay: rnd() * 5000 });
      const b = Object.assign({}, a); delete b.x; delete b.y; delete b.z; model("pod_house", b, sw); colModel("pod_house_col", b, sw);
    });

    // ---------------------------------------------------------------- PLAYERS (positions from the probe)
    const P = new Map();
    const pl = (id) => { let p = P.get(id); if (!p) { p = { id, x: 0, y: 0, z: 0, t: 0, crew: null, pick: null, st: "none", mk: null, mkKey: "", sg: null, sgKey: "", tempUntil: 0, roosted: 0, perch: new Map(), safeN: 0 }; P.set(id, p); } return p; };
    const probe = el("m-position-probe", { range: 900, interval: 300 }, STAGE);
    const onPos = (e) => {
      const id = e.detail && e.detail.connectionId; if (id === undefined || REMOTES.has(id)) return;
      const er = e.detail.elementRelative && e.detail.elementRelative.position;
      const dr = (e.detail.documentRelative && e.detail.documentRelative.position) || e.detail.position;
      const ok = (v) => v && typeof v.x === "number" && !isNaN(v.x);
      const S = SPOTS[YARD_SPOT];
      const pos = ok(er) ? er : ok(dr) ? { x: dr.x - S.x, y: dr.y - S.y, z: dr.z - S.z } : null;
      if (!pos) return;
      const p = pl(id); p.x = pos.x; p.y = pos.y; p.z = pos.z; p.t = now();
      const z = zoneOf(p); ZKNOWN.add(id); ["r", "c"].forEach((k) => { if (z[k]) ZSET[k].add(id); else ZSET[k].delete(id); });
      moveMark(p); moveSign(p);
      RR.onPos(p);
    };
    on(probe, "positionenter", onPos); on(probe, "positionmove", onPos);
    on(probe, "positionleave", (e) => { const id = e.detail && e.detail.connectionId; ZKNOWN.delete(id); ZSET.r.delete(id); ZSET.c.delete(id); });
    every(1000, zonePaint);
    // a crew moth flies over your head while you play; private words over your head (only you see them)
    function mark(p, crew) {
      if (!crew) { if (p.mk) { p.mk.remove(); p.mk = null; p.mkKey = ""; } return; }
      if (!p.mk) { p.mk = el("m-group", { x: r3(p.x), y: r3(p.y + 2.3), z: r3(p.z) }, LIVE); el("m-attr-lerp", { attr: "x,y,z", duration: 300 }, p.mk);
        const b = el("m-group", {}, p.mk); anim(b, "ry", 0, 360, 5000); const bb = el("m-group", { z: 0.5 }, b); anim(bb, "y", -0.15, 0.15, 900, { pingPong: true, easing: "easeInOutSine" });
        p.mk._m = model("glow_moth_" + crew, Object.assign({ ry: 90 }, S3(0.42)), bb); p.mkKey = crew; }
      else if (p.mkKey !== crew) { p.mk._m.setAttribute("src", url("glow_moth_" + crew)); p.mkKey = crew; }
    }
    function moveMark(p) { if (!p.mk) return; p.mk.setAttribute("x", r3(p.x)); p.mk.setAttribute("y", r3(p.y + 2.3)); p.mk.setAttribute("z", r3(p.z)); }
    function moveSign(p) { if (!p.sg) return; p.sg.setAttribute("x", r3(p.x)); p.sg.setAttribute("y", r3(p.y + 3.4)); p.sg.setAttribute("z", r3(p.z)); }
    function sign(p, key, ms) {
      if (ms) { p.tempUntil = now() + ms; later(ms + 30, () => { if (now() >= p.tempUntil - 5) sign(p, null); }); }
      if (!key) { if (p.sg) { p.sg.remove(); p.sg = null; p.sgKey = ""; } return; }
      if (!p.sg) { p.sg = el("m-group", { x: r3(p.x), y: r3(p.y + 3.4), z: r3(p.z), "visible-to": String(p.id) }, LIVE); el("m-attr-lerp", { attr: "x,y,z", duration: 300 }, p.sg);
        const b = el("m-group", {}, p.sg); anim(b, "ry", 0, 360, 9000); p.sg._m = model(key, S3(0.32), b); p.sgKey = key; }
      else if (p.sgKey !== key) { p.sg._m.setAttribute("src", url(key)); p.sgKey = key; }
    }

    // ---------------------------------------------------------------- FX: a little flight of glowing moths bursting up from a spot
    let MOTH_N = 0;
    function moths(x, y, z, n) {
      if (MOTH_N > 18) return;
      for (let i = 0; i < (n || 3); i++) {
        MOTH_N++;
        const a = rnd() * 360, [dx, dz] = polar(a, 3 + rnd() * 5);
        const g = el("m-group", { x, y, z, ry: a + 90 }, LIVE), mv = el("m-group", {}, g);
        fly(mv, "y", 0, 6 + rnd() * 6, 2400, "easeOutQuad"); fly(g, "x", x, x + dx, 2400, "easeOutQuad"); fly(g, "z", z, z + dz, 2400, "easeOutQuad");
        const s = el("m-group", {}, mv); fly(s, "sx", 0.9, 0.05, 2400, "easeInCubic"); const s2 = el("m-group", {}, s); fly(s2, "sy", 0.9, 0.05, 2400, "easeInCubic");
        const s3 = el("m-group", {}, s2); fly(s3, "sz", 0.9, 0.05, 2400, "easeInCubic");
        const w = el("m-group", {}, s3); anim(w, "rz", -25, 25, 240, { pingPong: true });
        model("glow_moth", {}, w);
        later(2500, () => { g.remove(); MOTH_N--; });
      }
    }

    // ---------------------------------------------------------------- THE BRANCHES: touch one and it LIGHTS UP and sings
    // (every limb: the glide route, the village boughs and the crown boughs; each plays a note by its height - climbing plays a melody)
    function note(k, x, y, z) { sfx("ng_note" + (1 + clamp(k, 0, 12)) + ".mp3", x, y, z, 0.75); }
    const BR = D.L.map(([fi, li, lv, ci, k, mid], i) => {
      const [g, a] = seat(lv, STAGE);
      const br = { i, k, g, a, li, lit: null, until: 0, on: new Map(), lastNote: -1e9, mid };
      br.base = model(F(fi), a, g);
      const col = colModel(F(ci), Object.assign({ "collision-interval": 200 }, a), g);
      on(col, "collisionstart", (e) => { const id = e.detail && e.detail.connectionId; if (id === undefined) return; br.on.set(id, (br.on.get(id) || 0) + 1); landed(br, id); });
      on(col, "collisionend", (e) => { const id = e.detail && e.detail.connectionId; const n = (br.on.get(id) || 0) - 1; if (n > 0) br.on.set(id, n); else br.on.delete(id); });
      return br;
    });
    function lightBranch(br, ms) {
      br.until = Math.max(br.until, now() + (ms || 7000));
      if (!br.lit) { br.lit = model(F(br.li), br.a, br.g); br.base.setAttribute("visible", "false"); }   // swap, never both (no flicker)
    }
    function landed(br, id) {
      const fresh = !br.lit;
      lightBranch(br);
      const p = P.get(id), at = p && now() - p.t < 2000 ? [p.x, p.y + 0.5, p.z] : br.mid;
      if (now() - br.lastNote > 900) { br.lastNote = now(); note(br.k, at[0], at[1], at[2]); }
      if (fresh) moths(at[0], at[1], at[2], 3);
    }
    every(500, () => { const t = now(); BR.forEach((br) => { if (br.lit && t > br.until && !br.on.size) { br.lit.remove(); br.lit = null; br.base.removeAttribute("visible"); } else if (br.lit && br.on.size) br.until = Math.max(br.until, t + 4000); }); });
    // THE TREE SINGS (touch a hearth's flame, or the host's "show"): every branch lights from the crown down, the scale falling
    let singAt = -1e9;
    const BY_HEIGHT = BR.slice().sort((a, b) => b.mid[1] - a.mid[1]);
    function sing() {
      if (now() - singAt < 9000) return false; singAt = now();
      BY_HEIGHT.forEach((br, n) => later(n * 170, () => { lightBranch(br, 9000); const [x, y, z] = br.mid; if (n % 2 === 0) note(br.k, x, y, z); if (n % 4 === 0) moths(x, y + 2, z, 2); }));
      return true;
    }
    D.H.forEach(([x, y, z, s, zn]) => {             // hearths: click the fire
      const g = el("m-group", { x, y, z }, zoneGroup(zn));
      const flame = model("hearth", Object.assign({ "cast-shadows": "false" }, S3(s)), g); colModel("hearth_col", S3(s), g);
      on(flame, "click", () => { sfx("ng_bell.mp3", x, y + 3, z, 0.9); moths(x, y + s * 0.8, z, 4); if (sing()) hostMsg("A HEARTH WAS STIRRED - THE TREE SINGS"); });
    });
    D.C.forEach(([x, y, z, ry, s, zn]) => {         // critters: click one and it hops and chirps
      const g = el("m-group", { x, y, z, ry }, zoneGroup(zn)), h = el("m-group", {}, g), t = el("m-group", {}, h);
      anim(t, "ry", -25, 25, 3800 + rnd() * 2000, { pingPong: true, easing: "easeInOutSine", delay: rnd() * 3000 });
      const m = model("bark_critter", S3(s), t); colModel("bark_critter_col", S3(s), t); let busy = 0;
      on(m, "click", () => { if (now() < busy) return; busy = now() + 1400; tween(h, "y", 0, s * 1.4, 380, "easeOutQuad"); later(400, () => tween(h, "y", s * 1.4, 0, 420, "easeInQuad")); sfx("ng_sparkle.mp3", x, y + 1, z, 0.7); });
    });

    // ---------------------------------------------------------------- THE ELEVATOR: a woven seed pod up the hollow heart of the trunk
    const EV = D.E, STOPS = EV.stops.map((s) => s[1]), PODY = (k) => STOPS[k] - EV.floor;
    const POD = el("m-group", { y: PODY(1) }, STAGE), TURN = el("m-group", { ry: 90 - EV.stops[1][2] }, POD);
    model("elevator_pod_e", S3(EV.s), TURN); model("own_pod_floor", S3(EV.s), TURN);     // (our own floor in the Meshy pod shell)
    colModel("elevator_pod_col", Object.assign({ "collision-interval": 100 }, S3(EV.s)), TURN);
    // the pod's door: a second pod shell turned round and a little smaller closes the doorway while it rides
    const podGate = colModel("elevator_gate_col", Object.assign({ y: -60 }, S3(EV.s)), TURN);
    // the panel inside: the floors' names - click one
    const PANEL = el("m-group", { y: EV.floor + 1.2, z: -EV.s * 0.42 }, TURN);
    EV.stops.forEach(([name], k) => { const w = model("wd_" + name, Object.assign({ y: (EV.stops.length - 1 - k) * 0.55, x: 0 }, S3(0.36)), PANEL); on(w, "click", (e) => request(k, e.detail && e.detail.connectionId)); });
    const hum = el("m-group", {}, POD);
    // landings: a lily-pad shield stands across the bridge end while the pod is away; the floor hole at the Root Hall is closed by a
    // lily pad that slides aside when the pod comes through; a lantern at every landing calls the pod
    const LAND = EV.stops.map(([name, y, az, gate, call, zn], k) => {
      let g = null;
      if (gate) { const gg = el("m-group", { y, ry: 90 - az }, STAGE); g = colModel("own_pad_col", { z: gate[0], y: gate[1], rx: -90, sx: gate[2], sy: gate[2], sz: gate[2] }, gg); }
      const lg = el("m-group", { x: call[0], y: call[1], z: call[2] }, zoneGroup(zn)), lm = model("seed_lantern", S3(2.0), lg);
      on(lm, "click", (e) => request(k, e.detail && e.detail.connectionId));
      return { name, y, gate: g, gy: gate ? gate[1] : 0, lg, glow: null };
    });
    const LID = el("m-group", { y: EV.lid.y }, STAGE), LIDX = el("m-group", { z: 0 }, LID);
    model("own_pad", S3(EV.lid.s), LIDX); colModel("own_pad_col", Object.assign({ "collision-interval": 150 }, S3(EV.lid.s)), LIDX);
    let lidOpen = false;
    function lid(open) { if (open === lidOpen) return; lidOpen = open; glide(LIDX, "z", open ? 0 : EV.lid.slide, open ? EV.lid.slide : 0, 2200, "easeInOutSine"); }
    const ROOTS = EV.stops.findIndex((s) => s[0] === "roots");
    const E = { at: 1, busy: false, req: new Set(), open: false, dir: 1, tok: 0 };
    const LIFT_SPEED = 9, DWELL = 7000;
    const moveMs = (a, b) => Math.round(Math.max(3500, Math.abs(STOPS[b] - STOPS[a]) / LIFT_SPEED * 1000 + 1800));
    function doors(open, k) {
      E.open = open;
      podGate.setAttribute("y", open ? "-60" : "0");
      const l = LAND[k]; if (l.gate) l.gate.setAttribute("y", String(open ? -300 : l.gy));
    }
    function request(k, id) {
      if (k === E.at && !E.busy) { if (!E.open) { doors(true, k); sfx("ng_lift_chime.mp3", 0, STOPS[k] + 2, 3, 0.7); } return; }
      E.req.add(k);
      const l = LAND[k]; if (!l.glow) { l.glow = el("m-group", {}, l.lg); const b = el("m-group", {}, l.glow); anim(b, "y", 0, 0.6, 500, { pingPong: true, easing: "easeInOutSine" }); }
      pump();
    }
    function pump() {
      if (E.busy) return;
      E.req.delete(E.at);
      if (!E.req.size) return;
      const ks = Array.from(E.req); let ahead = ks.filter((k) => (k - E.at) * E.dir > 0);
      if (!ahead.length) { E.dir = -E.dir; ahead = ks.filter((k) => (k - E.at) * E.dir > 0); }
      const next = ahead.sort((a, b) => Math.abs(a - E.at) - Math.abs(b - E.at))[0];
      const tok = ++E.tok; E.busy = true; E.deadline = now() + moveMs(E.at, next) + DWELL + 8000;
      const go = () => {
        if (E.tok !== tok) return;
        const ms = moveMs(E.at, next), from = PODY(E.at), to = PODY(next);
        const crosses = (Math.min(E.at, next) <= ROOTS && Math.max(E.at, next) >= ROOTS);
        if (crosses) lid(true);
        const startGo = () => {
          if (E.tok !== tok) return;
          glide(POD, "y", from, to, ms, "easeInOutSine");
          const r0 = 90 - EV.stops[E.at][2], r1 = 90 - EV.stops[next][2];
          let d = ((r1 - r0) % 360 + 540) % 360 - 180;
          glide(TURN, "ry", r0, r0 + d, ms, "easeInOutSine");
          const h = loopSound("ng_lift_hum.mp3", 0, 1.5, 0, 0.5, 4000, hum);
          later(ms, () => {
            h.remove(); if (E.tok !== tok) return;
            E.at = next; E.req.delete(next); const l = LAND[next]; if (l.glow) { l.glow.remove(); l.glow = null; }
            if (next !== ROOTS) lid(false);
            doors(true, next); sfx("ng_lift_chime.mp3", 0, STOPS[next] + 2, 3, 0.7);
            later(DWELL, () => { if (E.tok !== tok) return; E.busy = false; if (E.req.size) { doors(false, E.at); later(1100, pump); } });
          });
        };
        if (crosses && E.at !== ROOTS) later(2300, startGo); else startGo();
      };
      if (E.open) { doors(false, E.at); later(1100, go); } else go();
    }
    every(3000, () => { if (E.busy && now() > E.deadline) { E.tok++; E.busy = false; const y = PODY(E.at); glide(POD, "y", y, y, 1); doors(true, E.at); lid(E.at === ROOTS); hostMsg("ELEVATOR HEALED AT " + EV.stops[E.at][0].toUpperCase()); pump(); } });
    lid(true); doors(true, E.at);

    // ==========================================================
    // ROOST RUSH (the cave game)
    // ==========================================================
    const ARENA = el("m-group", { x: AC[0], z: AC[1] }, STAGE);
    const PADY = CF - A.pad_top * A.pad_s;
    const PET = A.petals.map(([x, z, a]) => {
      const g = el("m-group", { x: x - AC[0], y: PADY, z: z - AC[1], ry: a }, ARENA);
      model("own_pad", S3(A.pad_s), g);
      return { g, col: colModel("own_pad_col", S3(A.pad_s), g) };
    });
    const PERCH_LO = CF - A.perch_top * A.perch_s - 9, PERCH_HI = CF + 1.2 - A.perch_top * A.perch_s;
    const PERCH = A.perches.map(([x, z], i) => {
      const g = el("m-group", { x: x - AC[0], y: PERCH_LO, z: z - AC[1], ry: i * 47 }, ARENA); const base = model("own_perch", S3(A.perch_s), g);
      return { i, x, z, g, base, lit: null, pad: null, up: false };
    });
    // the boards over the arena (four faces): a word + a number
    const BOARDS = [0, 90, 180, 270].map((a) => { const [x, z] = polar(a, 4); const g = el("m-group", { x, y: CF + 17, z, ry: a }, ARENA);
      return { word: el("m-group", {}, g), num: el("m-group", { y: -2.6 }, g) }; });
    let wordNow = "", numNow = "";
    function boardWord(w) { if (w === wordNow) return; wordNow = w; BOARDS.forEach((b) => { while (b.word.firstChild) b.word.firstChild.remove(); if (w) model(w, S3(2.0), b.word); }); }
    function boardNum(n) { const s = n === null || n === undefined ? "" : String(clamp(n, 0, 99)); if (s === numNow) return; numNow = s;
      BOARDS.forEach((b) => { while (b.num.firstChild) b.num.firstChild.remove(); s.split("").forEach((ch, i) => model("wd_d" + ch, Object.assign({ x: (i - (s.length - 1) / 2) * 1.5 }, S3(2.2)), b.num)); }); }
    boardWord("wd_roostrush");
    const MUSIC = el("m-group", {}, ARENA);
    function musicOn() { musicOff(); if (!G.music) return; [[22, 0], [-22, 0], [0, 22], [0, -22]].forEach(([x, z]) => loopSound("ng_rr_music.mp3", x, CF + 6, z, 0.55 * G.vol, MUSIC_MS, MUSIC)); }
    function musicOff() { while (MUSIC.firstChild) MUSIC.firstChild.remove(); }

    const G = { ph: "idle", round: 0, crews: {}, elim: [], pts: {}, timers: [], rematch: null, lastCrews: null, music: true, vol: 1, lite: false, n: 0, result: null };
    const phaseLater = (ms, f) => { const h = later(ms, f); G.timers.push(h); return h; };
    const clearPhase = () => { G.timers.forEach(cancel); G.timers = []; };
    const inArena = (p) => Math.hypot(p.x - AC[0], p.z - AC[1]) < A.r + 0.5 && p.y > CF - 45 && p.y < CF + 8;
    const crewOf = (x, z) => { const dx = x - AC[0], dz = z - AC[1]; return CREWS.find((c) => Math.sign(dx || 1e-6) === CREW_SIDE[c][0] && Math.sign(dz || 1e-6) === CREW_SIDE[c][1]); };
    const alive = () => Array.from(P.values()).filter((p) => p.st === "in");
    const crewAlive = (c) => (G.crews[c] || []).filter((id) => (P.get(id) || {}).st === "in").length;
    const CAP_TOP = A.perch_top * A.perch_s;

    function perchUp(pc, lit) {
      pc.up = true; glide(pc.g, "y", PERCH_LO, PERCH_HI, 1500, "easeOutBack");
      if (lit) { pc.lit = model("own_perch_lit", S3(A.perch_s), pc.g); pc.base.setAttribute("visible", "false");
        pc.pad = colModel("own_perch_col", Object.assign({ "collision-interval": 100 }, S3(A.perch_s)), pc.g);
        on(pc.pad, "collisionstart", (e) => { const id = e.detail && e.detail.connectionId; if (id === undefined) return; const q = e.detail.position;
          if (q && typeof q.y === "number" && q.y < CAP_TOP * 0.8) return;          // touching the stalk is not roosting
          const p = pl(id); p.perch.set(pc.i, (p.perch.get(pc.i) || 0) + 1); p.roosted = now(); });
        on(pc.pad, "collisionend", (e) => { const id = e.detail && e.detail.connectionId; if (id === undefined) return; const p = pl(id); const n = (p.perch.get(pc.i) || 0) - 1; if (n > 0) p.perch.set(pc.i, n); else p.perch.delete(pc.i); p.roosted = now(); }); }
      else pc.pad = colModel("own_perch_col", S3(A.perch_s), pc.g);
    }
    function perchDown(pc) {
      if (!pc.up) return; pc.up = false; glide(pc.g, "y", PERCH_HI, PERCH_LO, 1800, "easeInCubic");
      if (pc.lit) { pc.lit.remove(); pc.lit = null; pc.base.removeAttribute("visible"); }
      if (pc.pad) { pc.pad.remove(); pc.pad = null; P.forEach((p) => p.perch.delete(pc.i)); }
    }
    let floorDown = false;
    function floorDrop(down) {
      floorDown = down;
      PET.forEach((pt, k) => later(k * 60, () => glide(pt.g, "y", down ? PADY : PADY - 16, down ? PADY - 16 : PADY, down ? 1100 : 2600, down ? "easeInQuad" : "easeInOutSine")));
      if (down) PET.forEach((pt) => pt.col.setAttribute("y", "-400"));
      else later(2700, () => { if (!floorDown) PET.forEach((pt) => pt.col.setAttribute("y", "0")); });
    }
    function play() {
      stopGame(true);
      G.ph = "lobby"; G.n++; G.round = 0; G.elim = []; G.crews = {}; G.pts = {}; G.result = null;
      P.forEach((p) => { p.st = "none"; p.crew = null; p.pick = null; p.perch.clear(); mark(p, null); sign(p, null); });
      boardWord("wd_crews"); boardNum(null);
      return "ROOST RUSH - CREWS OPEN: STAND IN YOUR CREW'S QUARTER OF THE LILY PADS (RED FRONT-LEFT, TEAL FRONT-RIGHT, MUSTARD BACK-LEFT, CREAM BACK-RIGHT). THEN start";
    }
    function start() {
      if (G.ph !== "lobby") return G.ph === "idle" ? "OPEN THE CREWS FIRST (play) - OR rematch" : "ALREADY RUNNING";
      CREWS.forEach((c) => { G.crews[c] = []; G.pts[c] = 0; });
      P.forEach((p) => {
        let c = null;
        if (G.rematch) c = G.rematch[p.id] || null;
        else if (p.t && now() - p.t < 4000 && inArena(p)) c = p.pick || crewOf(p.x, p.z);
        if (!c) return;
        p.crew = c; p.st = "in"; G.crews[c].push(p.id); mark(p, c); sign(p, "wd_" + c, 3000);
      });
      G.rematch = null;
      const n = alive().length;
      if (!n) { return "NOBODY IS ON THE ARENA - STAND ON THE LILY PADS, THEN start"; }
      G.ph = "ready"; boardWord("wd_ready"); boardNum(null);
      [3, 2, 1].forEach((d, i) => phaseLater(i * 1000, () => { boardNum(d); sfx("ng_tick.mp3", AC[0], CF + 10, AC[1], 0.9); }));
      phaseLater(3000, roundStart);
      return "START - " + CREWS.map((c) => c.toUpperCase() + " " + G.crews[c].length).join(", ");
    }
    function roundStart() {
      G.round++; G.ph = "glyde";
      PERCH.forEach(perchDown);
      boardWord("wd_dance"); boardNum(alive().length);
      musicOn();
      const ms = GLYDE_MS[0] + rnd() * (GLYDE_MS[1] - GLYDE_MS[0]);
      phaseLater(ms, findPhase);
      hostMsg("ROUND " + G.round + " - GLYDE! (" + alive().length + " UP)");
    }
    function findPhase() {
      G.ph = "find"; musicOff();
      const n = alive().length, K = clamp(Math.ceil(n * 0.72 / CAP), 1, PERCH.length);
      const order = PERCH.slice().sort(() => rnd() - 0.5).slice(0, K);
      order.forEach((pc, i) => later(i * 70, () => { perchUp(pc, true); moths(pc.x, CF + 2, pc.z, 2); }));
      boardWord("wd_find"); boardNum(K);
      const W = Math.round(FIND_MS[0] + (FIND_MS[1] - FIND_MS[0]) * clamp((G.round - 1) / 6, 0, 1));
      for (let s = Math.ceil(W / 1000); s >= 1; s--) phaseLater(W - s * 1000, () => sfx("ng_tick.mp3", AC[0], CF + 10, AC[1], 0.7));
      phaseLater(W, dropPhase);
    }
    function dropPhase() {
      G.ph = "drop"; boardWord("wd_drop"); boardNum(null);
      const lit = PERCH.filter((pc) => pc.lit);
      const onRoost = (p) => p.perch.size > 0 || (p.t && now() - p.t < 1500 && p.y > CF + 0.9 && lit.some((pc) => Math.hypot(p.x - pc.x, p.z - pc.z) < A.perch_r));
      const out = [], safe = [];
      alive().forEach((p) => (onRoost(p) ? safe : out).push(p));
      floorDrop(true); sfx("ng_drop.mp3", AC[0], CF + 3, AC[1], 0.9);
      safe.forEach((p) => { p.safeN++; G.pts[p.crew] = (G.pts[p.crew] || 0) + 1; sign(p, "wd_safe", 3000); });
      out.forEach((p) => { p.st = "out"; mark(p, null); sign(p, "wd_out", 6000); });
      later(400, () => sfx("ng_safe.mp3", AC[0], CF + 3, AC[1], 0.6));
      CREWS.forEach((c) => { if ((G.crews[c] || []).length && !crewAlive(c) && !G.elim.includes(c)) G.elim.push(c); });
      const left = CREWS.filter((c) => crewAlive(c) > 0), started = CREWS.filter((c) => (G.crews[c] || []).length);
      hostMsg("DROP! ROUND " + G.round + ": " + safe.length + " SAFE, " + out.length + " OUT - " + left.map((c) => c.toUpperCase() + " " + crewAlive(c)).join(", "));
      phaseLater(EXIT_MS, () => {
        floorDrop(false); PERCH.forEach(perchDown);
        const one = started.length > 1 ? left.length <= 1 : alive().length <= 1;
        if (one || !left.length || G.round >= MAX_ROUNDS) phaseLater(2800, () => finish(!left.length ? "everyone dropped" : G.round >= MAX_ROUNDS ? "rounds" : "last crew"));
        else phaseLater(3200, roundStart);
      });
    }
    function finish(reason) {
      G.ph = "results"; musicOff();
      const played = CREWS.filter((c) => (G.crews[c] || []).length);
      const elimIdx = (c) => { const i = G.elim.indexOf(c); return i < 0 ? 99 : i; };
      const rank = played.slice().sort((a, b) => crewAlive(b) - crewAlive(a) || elimIdx(b) - elimIdx(a) || (G.pts[b] || 0) - (G.pts[a] || 0)).concat(CREWS.filter((c) => !played.includes(c)));
      G.result = rank;
      G.lastCrews = {}; played.forEach((c) => G.crews[c].forEach((id) => { G.lastCrews[id] = c; }));
      const crews = {}; CREWS.forEach((c) => { crews[c] = { players: (G.crews[c] || []).length, standing: crewAlive(c), points: G.pts[c] || 0 }; });
      emit({ type: "result", game: "roostrush", n: G.n, rank, crews, reason });
      if (played.length) { boardWord("wd_" + rank[0]); phaseLater(2500, () => boardWord("wd_wins")); } else boardWord("wd_draw");
      boardNum(null); sfx("ng_win.mp3", AC[0], CF + 10, AC[1], 0.9);
      for (let i = 0; i < 8; i++) later(i * 400, () => { const [x, z] = polar(rnd() * 360, 6 + rnd() * 18); moths(AC[0] + x, CF + 2 + rnd() * 4, AC[1] + z, 2); });
      P.forEach((p) => { if (p.st === "in") sign(p, "wd_wins", 6000); });
      hostMsg("ROOST RUSH RESULT: " + rank.map((c) => c.toUpperCase() + " " + crewAlive(c) + " UP / " + (G.pts[c] || 0) + " PTS").join(" > ") + " - " + reason.toUpperCase());
      phaseLater(15000, () => { G.ph = "idle"; boardWord("wd_roostrush"); P.forEach((p) => { if (p.st !== "none") { p.st = "none"; mark(p, null); } }); });
    }
    function stopGame(quiet) {
      clearPhase(); musicOff(); PERCH.forEach(perchDown);
      if (floorDown) floorDrop(false);
      G.ph = "idle"; P.forEach((p) => { p.st = "none"; mark(p, null); sign(p, null); p.perch.clear(); });
      boardWord("wd_roostrush"); boardNum(null);
      return quiet ? null : "ROOST RUSH STOPPED";
    }
    const RR = {
      onPos(p) {
        if (G.ph !== "lobby") return;
        if (G.rematch) { const c = G.rematch[p.id]; if (c) mark(p, c); return; }
        if (inArena(p) && p.y > CF - 1) { const c = crewOf(p.x, p.z); if (c !== p.pick) { p.pick = c; mark(p, c); } }
        else if (p.pick) { p.pick = null; mark(p, null); }
      },
    };
    every(1000, () => { if (G.ph === "lobby") { const n = {}; CREWS.forEach((c) => (n[c] = 0)); P.forEach((p) => { if (p.pick && now() - p.t < 4000) n[p.pick]++; }); boardNum(CREWS.reduce((s, c) => s + n[c], 0)); G.lobby = n; } });

    // ---------------------------------------------------------------- the host mushroom at the island's front edge (unlabelled)
    { const hp = el("m-prompt", Object.assign({ message: "Host code + command", placeholder: "code + command" }, D.hostAt), STAGE);
      model("own_perch", S3(0.8), hp); on(hp, "prompt", (e) => command(e.detail && e.detail.value, e.detail && e.detail.connectionId)); }

    // ---------------------------------------------------------------- HOST COMMANDS
    function cmd(c, parts) {
      if (c === "play") return play();
      if (c === "start") return start();
      if (c === "stop") return stopGame();
      if (c === "end") { if (["glyde", "find", "drop", "ready"].indexOf(G.ph) < 0) return "NOT PLAYING"; clearPhase(); PERCH.forEach(perchDown); if (floorDown) floorDrop(false); finish("host"); return "ENDED BY THE HOST - RESULTS UP"; }
      if (c === "again") { if (G.ph === "glyde" || G.ph === "find" || G.ph === "drop") return "A GAME IS RUNNING - end IT FIRST"; return play(); }
      if (c === "rematch") { if (!G.lastCrews) return "NO CREWS TO REUSE YET"; const keep = G.lastCrews; play(); G.rematch = keep; phaseLater(4000, () => { if (G.ph === "lobby") hostMsg(start()); }); return "REMATCH - SAME CREWS, COUNTING IN"; }
      if (c === "teams") { try { G.rematch = JSON.parse(parts.slice(1).join(" ")); return "EVENT TEAMS LOADED (" + Object.keys(G.rematch).length + " PLAYERS) - play THEN start"; } catch (e) { return "teams {\"connectionId\":\"red\", ...}"; } }
      if (c === "rounds") { const v = Number(parts[1]); if (v > 0) MAX_ROUNDS = clamp(Math.round(v), 1, 30); return "ROOST RUSH: UP TO " + MAX_ROUNDS + " ROUNDS"; }
      if (c === "music") { const a = (parts[1] || "").toLowerCase();
        if (a === "off") { G.music = false; musicOff(); return "MUSIC OFF"; } if (a === "on") { G.music = true; if (G.ph === "glyde") musicOn(); return "MUSIC ON"; }
        if (a === "up" || a === "down") { G.vol = clamp(G.vol + (a === "up" ? 0.2 : -0.2), 0.2, 2); if (G.ph === "glyde") musicOn(); return "MUSIC " + Math.round(G.vol * 100) + "%"; }
        return "music on | off | up | down"; }
      if (c === "show") { return sing() ? "THE TREE SINGS" : "WAIT A MOMENT - IT IS STILL SINGING"; }
      if (c === "lite") { const a = String(parts[1] || "").toLowerCase(), want = a === "on" ? true : a === "off" ? false : !G.lite; if (want === G.lite) return "LITE MODE IS ALREADY " + (want ? "ON" : "OFF");
        G.lite = want; LITE_SET.forEach((g) => { if (want) { g._home = g.parentNode; if (g._home) g.remove(); } else if (g._home) { g._home.appendChild(g); g._home = null; } });
        return "LITE MODE " + (want ? "ON - THE CIRCLING MOTHS ARE REMOVED" : "OFF - EVERYTHING IS BACK"); }
      if (c === "refresh") { const p = STAGE.parentNode, nx = STAGE.nextSibling; STAGE.remove(); if (nx && nx.parentNode === p) p.insertBefore(STAGE, nx); else p.appendChild(STAGE); return "REFRESHED - THE SCENE IS RE-SENT TO EVERYONE"; }
      if (c === "lift") { const k = EV.stops.findIndex((s) => s[0] === (parts[1] || "").toLowerCase()); if (k < 0) return "lift " + EV.stops.map((s) => s[0]).join("|"); request(k); return "ELEVATOR CALLED TO " + EV.stops[k][0].toUpperCase(); }
      return null;
    }
    function game() {
      const crews = {}; CREWS.forEach((c) => { crews[c] = { n: (G.crews[c] || []).length, up: crewAlive(c), pts: G.pts[c] || 0 }; });
      return { ph: G.ph, round: G.round, maxRounds: MAX_ROUNDS, crews, lobby: G.ph === "lobby" ? G.lobby : null, rank: G.result, up: alive().length,
        elevator: EV.stops[E.at][0], liftBusy: E.busy, lit: BR.filter((b) => b.lit).length, lite: G.lite, music: G.music,
        inRooms: ZSET.r.size, inCave: ZSET.c.size, tracked: P.size };
    }
    function players() { return Array.from(P.values()).filter((p) => p.crew || p.pick).map((p) => [p.id, p.crew || p.pick || "", p.st, p.safeN]); }
    function left(id) { const p = P.get(id); if (!p) return; mark(p, null); sign(p, null); if (p.st === "in") p.st = "out"; ZKNOWN.delete(id); ZSET.r.delete(id); ZSET.c.delete(id);
      BR.forEach((b) => b.on.delete(id)); if (G.ph === "idle") P.delete(id); }
    function dispose() { clearPhase(); }
    return { command: cmd, game, players, left, dispose, skyFits, _test: { BR, E, request, sing, LAND, PET, PERCH, G, P, lid: () => lidOpen } };
  }
