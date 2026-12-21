  function buildWorld() {
    const STAGE = el("m-group", {});
    const LIVE = el("m-group", {}, STAGE);              // FX: moth bursts, signs, crew moths
    LIVE_FX = () => LIVE;
    const A = D.A, CF = A.cf, AC = A.c;
    const LITE_SET = [];
    const F = (i) => D.F[i];
    // v9: INVISIBLE boxes, exactly as in the Spire - never seen, only felt or clicked (every visual is still a GLB model)
    const pad = (attrs, parent) => el("m-cube", Object.assign({ collide: "true", "collision-interval": 100, "cast-shadows": "false", color: "#000000", visible: "false" }, attrs), parent);
    const hitBox = (attrs, parent) => el("m-cube", Object.assign({ color: "#ffffff", opacity: 0, collide: "false", "cast-shadows": "false" }, attrs), parent);

    // ---------------------------------------------------------------- zones (frame rate): the rooms inside the trunk and the cave
    // are only sent to the players who are there (players we haven't placed yet see everything)
    const ZONES = { r: el("m-group", {}, STAGE), c: el("m-group", {}, STAGE), t: el("m-group", { "visible-to": "-1" }, STAGE) };
    const ZSET = { r: new Set(), c: new Set(), t: new Set() };
    const ZKNOWN = new Set();
    // v11: "r" reaches the trunk wall everywhere (the climb runs up it); "t" = up in the treehouse (only they see its golden sky)
    function zoneOf(p) { const rr = Math.hypot(p.x, p.z); return { r: rr < 72 && p.y > -6 && p.y < 238.6, c: p.y < -14, t: p.y > 234 && rr < 100 }; }
    const TOUCH_T = new Map();
    function touchZone(e, up) { const id = e.detail && e.detail.connectionId; if (typeof id !== "number") return;
      if (up) { TOUCH_T.set(id, now()); if (!ZSET.t.has(id)) { ZSET.t.add(id); zonePaint(); } }
      else if (TOUCH_T.has(id)) { TOUCH_T.delete(id); if (!ZKNOWN.has(id) && ZSET.t.delete(id)) zonePaint(); } }
    // v11h: the owner kept NOT seeing things that should be there (the climb pads, the treehouse furniture) - the position probe
    // does not always place him right, so the trunk + cave zones are no longer hidden by default ("zones on" turns it back on)
    let ZONING = false;
    function zonePaint() {
      ["r", "c", "t"].forEach((k) => { if (!ZONING && k !== "t") { if (ZONES[k].hasAttribute("visible-to")) ZONES[k].removeAttribute("visible-to"); return; } const ids = []; ONLINE.forEach((id) => { if ((k !== "t" && !ZKNOWN.has(id)) || ZSET[k].has(id)) ids.push(id); });
        const v = ids.length ? ids.join(" ") : "-1"; if (ZONES[k].getAttribute("visible-to") !== v) ZONES[k].setAttribute("visible-to", v); });
    }
    const zoneGroup = (z) => (z === 1 ? ZONES.r : z === 2 ? ZONES.c : STAGE);

    // ---------------------------------------------------------------- THE SKY (only at the "here" spot - the show has its own)
    const SKY = el("m-group", {}, STAGE);
    // v11f (owner: "add a button on the remote to remove the night dome ... sometimes we want to see daylight"): "sky off|on"
    let NIGHT = true;
    function nightSky(on) { NIGHT = !!on; while (SKY.firstChild) SKY.firstChild.remove(); if (!NIGHT) return;
      const s = el("m-group", {}, SKY); anim(s, "ry", 0, 360, 2400000); model("ng_sky", S3(900), s);
      const [mx, mz] = polar(-30, 640); model("ng_moon", Object.assign({ x: mx, y: 430, z: mz }, S3(40)), SKY); }
    nightSky(true);
    // v11: up in the treehouse the tree is closer to the sun - a golden-hour sky (only the players up there see it)
    { const g = el("m-group", { y: 240 }, ZONES.t); model("own_sky_gold", S3(700), g); }
    if (D.TH) { const sS = 1.95, g = el("m-group", { x: D.TH.sign[0] + 0.101 * sS, y: D.TH.sign[1] - 0.1, z: D.TH.sign[2] + 0.48 }, STAGE); model("wd_title", S3(sS), g);   // v11f: centred on the board (the word's own middle is 0.1 left of its origin), a little smaller, standing proud of the board face
      const gp = el("m-group", { x: D.TH.gp[0], y: D.TH.gp[1] + 5.6, z: D.TH.gp[2], ry: 180 - 70 }, STAGE), gb = el("m-group", {}, gp);
      anim(gb, "y", -0.2, 0.2, 3600, { pingPong: true, easing: "easeInOutSine" }); model("wd_glydept", S3(0.5), gb); }
    // v11b: the treehouse's own furniture (Blender props, instanced) and the fires in its fireplaces (flame cards from the castle
    // build, flickering, with a crackle) - only sent to the players up there
    (D.THP || []).forEach(([f, x, y, z, ry]) => model(f, { x, y, z, ry }, STAGE));   // v11f: furniture for everyone (owner saw none: the "up there" zone never switched on for him, but the furniture's solid boxes were there = invisible objects)
    // v11c: wayfinding words in the treehouse (up to the lookout, down to the lift, out to the balconies), gently bobbing
    (D.THS || []).forEach(([f, x, y, z, ry, s], k) => { const g = el("m-group", { x, y, z, ry }, STAGE), b = el("m-group", {}, g);
      anim(b, "y", -0.08, 0.08, 3400 + k * 53, { pingPong: true, easing: "easeInOutSine" }); model(f, S3(s), b); });
    (D.THF || []).forEach(([x, y, z, ry], k) => {
      const g = el("m-group", { x, y, z, ry: ry || 0 }, STAGE);
      [[0, 0.95, 640, 820], [90, 0.78, 760, 980]].forEach(([r, s, p1, p2], j) => {
        const a = el("m-group", { ry: r }, g); anim(a, "sy", s * 0.86, s * 1.1, p1 + k * 37, { pingPong: true, easing: "easeInOutSine" });
        const b = el("m-group", {}, a); anim(b, "sx", 0.94, 1.06, p2, { pingPong: true, easing: "easeInOutSine" });
        model("citadel_fx_fire", { sx: s, sz: s }, b);
      });
      loopSound("fire_crackle.mp3", x, y + 0.5, z, 0.5, 12042, g);
    });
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
      if (ci >= 0) { const c = colModel(F(ci), a, z === 0 ? g : seat(lv, STAGE)[0]);
        // v11f: standing on the crown floor / the treehouse also tells us you are "up there" (the golden-hour sky), even when the
        // position tracker says nothing; touching any other floor ends it
        const up = /^own_(crown|treehouse)_col/.test(F(ci));
        c.setAttribute("collision-interval", "500");
        on(c, "collisionstart", (e) => touchZone(e, up)); if (up) on(c, "collisionmove", (e) => touchZone(e, up)); }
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
    // v9 RIDEABLE MOTHS (owner: "it would be amazing if the butterflies can come near enough to the branches that you can jump on
    // one and ride around on its back"): big moths fly slow circles that pass just outside the tips of the bare branches (search:
    // own_mothpaths.py - every circle stays >= 1.2 m clear of every solid).  The ride is SPIRE-BOAT style: the group only SLIDES
    // (x and z each swing back and forth on a sine - together an exact circle, nothing spins), its flat invisible back carries you;
    // only the moth you see turns to face where it flies and flaps.
    (D.RIDE || []).forEach(([R, y, per, start]) => {
      const T = per * 1000, d = (start / 360) * T;
      const g = el("m-group", { x: -R, y, z: 0 }, STAGE);
      anim(g, "x", -R, R, T / 2, { pingPong: true, easing: "easeInOutSine", delay: d });
      anim(g, "z", -R, R, T / 2, { pingPong: true, easing: "easeInOutSine", delay: d + T / 4 });
      pad({ y: 0.55, width: 6.2, height: 0.7, depth: 6.2 }, g);                         // the back you stand on (top 0.9 m up)
      const head = el("m-group", { ry: 180 }, g); anim(head, "ry", 180, -180, T, { delay: d });   // v11f: faces the way it flies (heading = 180 - phase; was spinning the wrong way)
      const flap = el("m-group", {}, head); anim(flap, "rz", -6, 6, 1400, { pingPong: true, easing: "easeInOutSine" });
      model("glow_moth", Object.assign({ y: 0.2 }, S3(5.5)), flap);
    });
    // v11 MOTH LIFTS (the climb's riding moths and the Updraft): a big moth flies a fixed path there and back, stopping at every
    // point for a few seconds; its flat invisible back carries you (Spire-boat style: the group only slides, the moth you see turns).
    function mothLift(pts, speed, dwell) {
      const g = el("m-group", { x: pts[0][0], y: pts[0][1], z: pts[0][2] }, STAGE);
      pad({ y: 0.55, width: 6.2, height: 0.7, depth: 6.2 }, g);
      const head = el("m-group", {}, g), flap = el("m-group", {}, head);
      anim(flap, "rz", -6, 6, 1400, { pingPong: true, easing: "easeInOutSine" });
      model("glow_moth", Object.assign({ y: 0.2 }, S3(5.5)), flap);
      const route = pts.concat(pts.slice(0, -1).reverse());            // there and back
      let i = 0, ry = 0;
      { const dx = pts[1][0] - pts[0][0], dz = pts[1][2] - pts[0][2]; if (Math.hypot(dx, dz) > 1) { ry = (Math.atan2(dx, dz) * 180) / Math.PI; head.setAttribute("ry", String(r3(ry))); } }
      const leg = () => {
        const a = route[i % route.length], b = route[(i + 1) % route.length]; i++;
        const dx = b[0] - a[0], dy = b[1] - a[1], dz = b[2] - a[2], L = Math.hypot(dx, dy, dz);
        const ms = Math.max(2500, (L / speed) * 1000);
        if (Math.hypot(dx, dz) > 1) { const t = (Math.atan2(dx, dz) * 180) / Math.PI; let d = ((t - ry) % 360 + 540) % 360 - 180; if (Math.abs(d) > 1) glide(head, "ry", ry, ry + d, 1400, "easeInOutSine"); ry += d; }   // v11f: turns round to face where it flies
        ["x", "y", "z"].forEach((k, j) => glide(g, k, a[j], b[j], ms, "easeInOutSine"));
        later(ms + dwell, leg);
      };
      later(dwell, leg);
      return g;
    }
    if (D.CLIMB) D.CLIMB.moths.forEach((m) => mothLift([m.slice(0, 3), m.slice(3, 6)], 4.0, 5500));
    // v11h THE MOTH RIDE: one big moth loops island landing -> Hearth deck -> Village deck and back, waiting at each stop
    // (only there - between stops it flies on without pausing); step on its back at any stop.
    if (D.MRIDE) {
      const pts = D.MRIDE.route, ST = new Set(D.MRIDE.stops), SPEED = 7.5, WAIT = 9000;
      const g = el("m-group", { x: pts[0][0], y: pts[0][1], z: pts[0][2] }, STAGE);
      pad({ y: 0.55, width: 6.2, height: 0.7, depth: 6.2 }, g);
      const head = el("m-group", {}, g), bob = el("m-group", {}, head), flap = el("m-group", {}, bob);
      anim(flap, "rz", -6, 6, 1400, { pingPong: true, easing: "easeInOutSine" });
      model("glow_moth_teal", Object.assign({ y: 0.2 }, S3(5.5)), flap);
      const order = pts.map((_, i) => i).concat(pts.map((_, i) => i).slice(0, -1).reverse());      // there and back
      let i = 0, ry = 0;
      const legGo = () => {
        const ia = order[i % order.length], ib = order[(i + 1) % order.length]; i++;
        const a = pts[ia], b = pts[ib], dx = b[0] - a[0], dy = b[1] - a[1], dz = b[2] - a[2], L = Math.hypot(dx, dy, dz);
        const ms = Math.max(1200, (L / SPEED) * 1000), ease = ST.has(ia) || ST.has(ib) ? "easeInOutSine" : "linear";
        if (Math.hypot(dx, dz) > 1) { const t = (Math.atan2(dx, dz) * 180) / Math.PI; let d = ((t - ry) % 360 + 540) % 360 - 180; if (Math.abs(d) > 1) glide(head, "ry", ry, ry + d, Math.min(1400, ms), "easeInOutSine"); ry += d; }
        ["x", "y", "z"].forEach((k, j) => glide(g, k, a[j], b[j], ms, ease));
        later(ms + (ST.has(ib) ? WAIT : 0), legGo);
      };
      later(WAIT, legGo);
      const [lx, ly, lz, top] = D.MRIDE.landing;
      const s1 = el("m-group", { x: lx, y: top + 4.2, z: lz, ry: D.MRIDE.ry }, STAGE), s1b = el("m-group", {}, s1);
      anim(s1b, "y", -0.2, 0.2, 3600, { pingPong: true, easing: "easeInOutSine" }); model("wd_mothride", S3(0.6), s1b);
      D.MRIDE.signs.forEach(([x, y, z, r]) => { const sg = el("m-group", { x, y, z, ry: r }, STAGE), sb = el("m-group", {}, sg);
        anim(sb, "y", -0.15, 0.15, 3300, { pingPong: true, easing: "easeInOutSine" }); model("wd_mothride", S3(0.38), sb); });
    }
    if (D.UPD) {
      mothLift(D.UPD.path, 6.5, 6000);
      const [hx, hz] = D.UPD.hole, sg = el("m-group", { x: hx, y: 5.2, z: hz + 10.5 }, STAGE), sb = el("m-group", {}, sg);
      anim(sb, "y", -0.25, 0.25, 3800, { pingPong: true, easing: "easeInOutSine" }); model("wd_updraft", S3(0.75), sb);
    }
    // v11e BOUNCE MUSHROOMS (Hearth + Village decks): hop on a cap - it squashes, then springs you H m up its stretching stem
    // (a moving floor, like the moth lifts), waits for you to step off, and sinks back.  The deck's one lifts you to the giant
    // mushroom tower's shelf, the shelf's one to the SECRET LOOKOUT on top; touch the glow seed there and it chimes, moths burst
    // out and you see "You found it!" (only you).
    if (D.BNC) {
      const B = D.BNC;
      D.BNC.levels.forEach((lv) => {
        const a = (lv.ry * Math.PI) / 180, ca = Math.cos(a), sa = Math.sin(a);
        const W = (q) => [lv.c[0] + ca * q[0] + sa * q[2], lv.c[1] + q[1], lv.c[2] - sa * q[0] + ca * q[2]];
        const root = el("m-group", { x: lv.c[0], y: lv.c[1], z: lv.c[2], ry: lv.ry }, STAGE);
        [B.A, B.B].forEach((at, k) => {
          const w = W(at), base = el("m-group", { x: at[0], y: at[1], z: at[2] }, root);
          model("own_bsh_base", {}, base); pad({ y: 0.16, width: 1.2, height: 0.32, depth: 1.2 }, base);
          const L0 = 0.05, stem = el("m-group", { y: 0.3, sy: L0 }, base); model("own_bsh_stem", {}, stem);
          const cap = el("m-group", { y: B.cap_top }, base), squash = el("m-group", {}, cap), wob = el("m-group", {}, squash);
          anim(wob, "rz", -2.5, 2.5, 2600 + k * 700, { pingPong: true, easing: "easeInOutSine" });
          model("own_bsh_cap_" + lv.v, {}, wob);
          const pads = [0, 45].map((r) => pad({ y: -0.25, ry: r, width: 2.9, height: 0.5, depth: 2.9 }, cap));
          let busy = false;
          const UP = 1500, HOLD = 4200, DOWN = 3600, top = B.cap_top + B.H;
          const go = () => {
            if (busy) return; busy = true;
            tween(squash, "sy", 1, 0.72, 170, "easeOutQuad"); note(3, w[0], w[1] + 1, w[2]);
            later(170, () => {
              tween(squash, "sy", 0.72, 1, 520, "easeOutBack");
              glide(cap, "y", B.cap_top, top, UP, "easeOutQuad"); tween(stem, "sy", L0, L0 + B.H, UP, "easeOutQuad");
              [5, 8, 12].forEach((n, i) => later(110 * (i + 1), () => note(n, w[0], w[1] + 2 + 3 * i, w[2])));
            });
            later(170 + UP + HOLD, () => { glide(cap, "y", top, B.cap_top, DOWN, "easeInOutSine"); tween(stem, "sy", L0 + B.H, L0, DOWN, "easeInOutSine"); });
            later(170 + UP + HOLD + DOWN + 500, () => { busy = false; });
          };
          pads.forEach((p) => on(p, "collisionstart", go));
        });
        // the glow seed on the lookout
        const sw = W(B.seed), sg = el("m-group", { x: B.seed[0], y: B.seed[1], z: B.seed[2] }, root), bob = el("m-group", {}, sg), spin = el("m-group", {}, bob);
        anim(bob, "y", -0.12, 0.12, 2400, { pingPong: true, easing: "easeInOutSine" }); anim(spin, "ry", 0, 360, 7000);
        model("own_bseed", {}, spin);
        const sp = pad({ width: 1.0, height: 1.0, depth: 1.0 }, sg); let lastT = -1e9;
        on(sp, "collisionstart", (e) => {
          const id = e.detail && e.detail.connectionId; if (id === undefined) return;
          const p = P.get(id); if (p) sign(p, "wd_found", 4500);
          if (now() - lastT < 2500) return; lastT = now();
          [0, 4, 7, 12].forEach((n, i) => later(i * 150, () => note(n, sw[0], sw[1], sw[2])));
          moths(sw[0], sw[1] + 0.5, sw[2], 6);
        });
        // signs: "Bounce Mushroom" by the deck's one (facing the doorway), "Secret Lookout" turning slowly over the top
        const s1 = el("m-group", { x: B.sign_bounce[0], y: B.sign_bounce[1], z: B.sign_bounce[2], ry: lv.sign_ry || 0 }, root), s1b = el("m-group", {}, s1);
        anim(s1b, "y", -0.15, 0.15, 3300, { pingPong: true, easing: "easeInOutSine" }); model("wd_bounce", S3(0.3), s1b);
        const s2 = el("m-group", { x: B.sign_secret[0], y: B.sign_secret[1], z: B.sign_secret[2] }, root), s2b = el("m-group", {}, s2);
        anim(s2b, "ry", 0, 360, 24000); model("wd_secret", S3(0.34), s2b);
      });
    }
    // v11h GLOWCAP TRAIL signs (the caps themselves are one merged static model + one solid, in D.S)
    (D.TRAIL ? D.TRAIL.signs : []).forEach(([x, y, z, ry], k) => {
      const sg = el("m-group", { x, y, z, ry }, STAGE), sb = el("m-group", {}, sg);
      anim(sb, "y", -0.18, 0.18, 3400 + k * 500, { pingPong: true, easing: "easeInOutSine" }); model("wd_glowcap", S3(0.42), sb);
    });
    if (D.CLIMB) { const [cx, cy, cz] = D.CLIMB.start, t = (Math.atan2(-cx, 40 - cz) * 180) / Math.PI;
      const sg = el("m-group", { x: cx, y: cy + 3.6, z: cz, ry: t }, ZONES.r), sb = el("m-group", {}, sg);
      anim(sb, "y", -0.2, 0.2, 3600, { pingPong: true, easing: "easeInOutSine" }); model("wd_climb", S3(0.6), sb); }
    // v11h POD HOUSES you can go into: bigger, the door turned to the trunk, a room with a nest bed inside.  They no longer sway
    // (you stand inside them now) - the lantern inside and the glow vines do the moving.
    D.POD.forEach(([lv]) => {
      const [g, a] = seat(lv, STAGE); const top = el("m-group", { x: a.x || 0, y: a.y || 0, z: a.z || 0 }, g);
      const b = Object.assign({}, a); delete b.x; delete b.y; delete b.z;
      model("own_pod_shell", b, top); model("own_pod_in", b, top); colModel("own_pod_col", b, top);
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
      const z = zoneOf(p); ZKNOWN.add(id); ["r", "c", "t"].forEach((k) => { if (z[k] || (k === "t" && now() - (TOUCH_T.get(id) || -1e9) < 3000)) ZSET[k].add(id); else ZSET[k].delete(id); });
      moveMark(p); moveSign(p);
      RR.onPos(p);
    };
    on(probe, "positionenter", onPos); on(probe, "positionmove", onPos);
    on(probe, "positionleave", (e) => { const id = e.detail && e.detail.connectionId; ZKNOWN.delete(id); ZSET.r.delete(id); ZSET.c.delete(id); ZSET.t.delete(id); });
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
    // v11f (owner: "the first time i jump on a branch, it turns invisible for some reason until i jump on it again"): the lit branch is
    // a separate model; the first time anyone lights one it still has to download - the dark one was already hidden, so there was
    // nothing. Every swap-in model is now quietly downloaded first (the Spire's firework pre-load): microscopic, far below the island,
    // at build and again for each player 30 s after they join, then removed.
    const PRE = Array.from(new Set(BR.map((br) => F(br.li)).concat(["own_perch_lit", "own_perch"])));
    function preload(ms, id) {
      const g = el("m-group", Object.assign({ y: -600, sx: 0.002, sy: 0.002, sz: 0.002 }, id !== undefined ? { "visible-to": String(id) } : {}), STAGE);
      PRE.forEach((f) => model(f, { collide: "false", "cast-shadows": "false" }, g));
      later(ms, () => g.remove());
    }
    later(3000, () => preload(20000));
    window.addEventListener("connected", (e) => { const id = e.detail && e.detail.connectionId; if (id === undefined) return;
      later(30000, () => { if (ONLINE.has(id) && !REMOTES.has(id)) preload(25000, id); }); });
    // v9 (owner: "too much ringing... 1 beautiful ring is good but I don't want to hear it 100 times while walking"):
    // ONE ring when a dark branch lights up - never again while it stays lit - and at most one ring per player every 4 s
    const RING_AT = new Map();
    function landed(br, id) {
      const fresh = !br.lit;
      lightBranch(br);
      if (!fresh) return;
      const p = P.get(id), at = p && now() - p.t < 2000 ? [p.x, p.y + 0.5, p.z] : br.mid;
      if (now() - (RING_AT.get(id) || -1e9) > 4000 && now() - br.lastNote > 8000) { RING_AT.set(id, now()); br.lastNote = now(); note(br.k, at[0], at[1], at[2]); }
      moths(at[0], at[1], at[2], 3);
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

    // ---------------------------------------------------------------- THE ELEVATOR (v9: the Spire lift, ported)
    // a woven seed pod up the hollow heart of the trunk.  What carries you is SPIRE-STYLE: a 1.2 m thick floor of invisible boxes and a
    // ring of 16 invisible wall pieces, all in the pod's group that only moves UP/DOWN (never turns).  Only the pod's visible shell turns
    // to face each floor's bridge.  At a stop the three wall pieces facing that bridge drop away while the doors are open.
    // Buttons are invisible click boxes over the floor names and the call lanterns (small models are hard to click).
    const EV = D.E, STOPS = EV.stops.map((s) => s[1]), PODY = (k) => STOPS[k] - EV.floor;
    const POD = el("m-group", { y: PODY(1) }, STAGE), TURN = el("m-group", { ry: 90 - EV.stops[1][2] }, POD);
    model("elevator_pod_e", S3(EV.s), TURN); model("own_pod_floor", S3(EV.s), TURN);     // (our own floor in the Meshy pod shell)
    const PR = EV.s * 0.67, SEG = 16, WALL_H = 2.4, CHORD = 2 * (PR + 0.08) * Math.tan(Math.PI / SEG) + 0.06;
    for (let k = 0; k < 8; k++) pad({ y: EV.floor - 0.6, ry: k * 22.5, width: 2 * PR, height: 1.2, depth: 2 * PR * Math.tan(Math.PI / 16) + 0.04 }, POD);   // floor, top flush
    const WALLS = [];
    for (let k = 0; k < SEG; k++) {
      const a = (k + 0.5) * 360 / SEG, ar = a * Math.PI / 180, r = PR + 0.08;
      const w = pad({ x: r * Math.cos(ar), y: EV.floor + WALL_H / 2, z: r * Math.sin(ar), ry: 90 - a, width: CHORD, height: WALL_H, depth: 0.16 }, POD);
      w._a = a; w._y = EV.floor + WALL_H / 2; WALLS.push(w);
    }
    const facing = (k) => WALLS.filter((w) => Math.abs(((w._a - EV.stops[k][2]) % 360 + 540) % 360 - 180) < 34);
    // the panel inside: the floors' names - click one (a click box over each name)
    // v11f (owner: "tree house words are barely visible"): 5 floors now - the panel sits lower and a little further in from the
    // pod's curving shell, so the top name (Treehouse) is no longer cut off by the roof of the pod
    const PANEL = el("m-group", { y: EV.floor + 0.85, z: -EV.s * 0.34 }, TURN);
    EV.stops.forEach(([name], k) => {
      const y = k * 0.47;                                  // v10: the Hollow at the bottom ... v11: the Treehouse on top
      model("wd_" + name, Object.assign({ y, x: 0 }, S3(0.36)), PANEL);
      const hb = hitBox({ y, z: 0.05, width: 1.6, height: 0.44, depth: 0.25 }, PANEL);
      on(hb, "click", (e) => request(k, e.detail && e.detail.connectionId));
    });
    const hum = el("m-group", {}, POD);
    // landings: a lily-pad shield stands across the bridge end while the pod is away; the floor hole at the Root Hall is closed by a
    // lily pad that slides aside when the pod comes through; a lantern at every landing calls the pod (click box round it)
    const CALL_R = 8.0;
    // stepping on a call pad: only when the pod is somewhere else (or shut here) - people walking out of the pod don't hold it
    function callFrom(k, id) { const l = LAND[k]; if (now() - l.callT < 2500) return; if (k === E.at && !E.busy && E.open) return;
      if (E.busy && E.target === k) return; l.callT = now(); request(k, id); sfx("ng_tick.mp3", 0, STOPS[k] + 1, 0, 0.6); }
    const LAND = EV.stops.map(([name, y, az, gate, call, zn], k) => {
      let g = null;
      let isDoor = false;
      if (gate === "door") { const gg = el("m-group", { y, ry: 90 - az }, STAGE); g = el("m-group", {}, gg); model("own_th_door", {}, g); colModel("own_th_door_col", {}, g); isDoor = true; }   // v11 treehouse door
      else if (gate) { const gg = el("m-group", { y, ry: 90 - az }, STAGE); g = colModel("own_pad_col", { z: gate[0], y: gate[1], rx: -90, sx: gate[2], sy: gate[2], sz: gate[2] }, gg); }
      const lg = el("m-group", { x: call[0], y: call[1], z: call[2] }, zoneGroup(zn)); model("seed_lantern", S3(2.0), lg);
      const hb = hitBox({ y: -1.3, width: 2.2, height: 3.0, depth: 2.2 }, lg);
      on(hb, "click", (e) => request(k, e.detail && e.detail.connectionId));
      // v10: CALL PAD - a small glowing lily pad on the floor 8 m out from the lift with "Call the Lift" over it.
      // Step on it (or click the words) and the pod comes to this floor. Detected Spire-style: an invisible box 6 cm proud of the pad.
      const cv = el("m-group", { y, ry: 90 - az }, zoneGroup(zn)), cs = el("m-group", { y, ry: 90 - az }, STAGE);
      model("own_pad_lit", { z: CALL_R, y: 0.06 - 0.154, sx: 1.25, sy: 0.2, sz: 1.25 }, cv);
      const wb = el("m-group", { z: CALL_R, y: 2.5 }, cv); anim(wb, "y", 2.35, 2.65, 3200, { pingPong: true, easing: "easeInOutSine" }); model("wd_call", S3(0.36), wb);
      const step = pad({ z: CALL_R, y: 0.06 - 0.15, width: 1.7, height: 0.3, depth: 1.7, "collision-interval": 90 }, cs);
      const onStep = (e) => { const id = e.detail && e.detail.connectionId; if (typeof id !== "number") return; callFrom(k, id); };
      on(step, "collisionstart", onStep); on(step, "collisionmove", onStep);
      on(hitBox({ z: CALL_R, y: 2.5, width: 2.4, height: 0.9, depth: 0.4 }, cs), "click", (e) => request(k, e.detail && e.detail.connectionId));
      return { name, y, gate: g, gy: gate && !isDoor ? gate[1] : 0, isDoor, up: false, lg, glow: null, callT: -1e9 };
    });
    const LID = el("m-group", { y: EV.lid.y }, STAGE), LIDX = el("m-group", { z: 0 }, LID);
    model("own_pad", S3(EV.lid.s), LIDX); colModel("own_pad_col", Object.assign({ "collision-interval": 150 }, S3(EV.lid.s)), LIDX);
    let lidOpen = false;
    function lid(open) { if (open === lidOpen) return; lidOpen = open; glide(LIDX, "z", open ? 0 : EV.lid.slide, open ? EV.lid.slide : 0, 2200, "easeInOutSine"); }
    const ROOTS = EV.stops.findIndex((s) => s[0] === "roots");
    const E = { at: 1, busy: false, req: new Set(), open: false, dir: 1, tok: 0, deadline: 0, target: undefined, heals: 0 };
    const LIFT_SPEED = 9, DWELL = 7000;
    const moveMs = (a, b) => Math.round(Math.max(3500, Math.abs(STOPS[b] - STOPS[a]) / LIFT_SPEED * 1000 + 1800));
    // re-send where something is to every screen without moving it (Spire v52): a fresh, already-finished animation from here to here
    function resync(n, attr) {
      const v = parseFloat(n.getAttribute(attr) || "0"), prev = n._rs;
      const a = el("m-attr-anim", { attr, start: r3(v), end: r3(v), duration: 50, loop: "false", easing: "linear", "start-time": Math.round(now()) - 100 }, n);
      n._rs = a; if (prev && prev.parentNode) prev.remove();
    }
    function doors(open, k) {
      E.open = open;
      WALLS.forEach((w) => w.setAttribute("y", String(w._y)));                       // all wall pieces up...
      if (open) facing(k).forEach((w) => w.setAttribute("y", "-300"));              // ...except the ones facing this floor's bridge
      const l = LAND[k];
      if (l.isDoor) { if (open !== l.up) { glide(l.gate, "y", l.up ? 4.3 : 0, open ? 4.3 : 0, 1000, "easeInOutSine"); l.up = open; } }   // v11 the treehouse door rises into the wall
      else if (l.gate) l.gate.setAttribute("y", String(open ? -300 : l.gy));
    }
    function arrive(k) {
      const l = LAND[k]; if (l.glow) { l.glow.remove(); l.glow = null; }
      doors(true, k); sfx("ng_lift_chime.mp3", 0, STOPS[k] + 2, 3, 0.7);
    }
    function request(k, id) {
      if (heal("button")) { E.req.add(k); pump(); return; }
      if (k === E.at && !E.busy) {
        // already here: (re)open, and re-send the pod's place + the doors to every screen (a screen that missed a step catches up)
        doors(true, k); resync(POD, "y"); resync(TURN, "ry"); sfx("ng_lift_chime.mp3", 0, STOPS[k] + 2, 3, 0.7);
        return;
      }
      E.req.add(k);
      const l = LAND[k]; if (!l.glow) { l.glow = el("m-group", {}, l.lg); const b = el("m-group", {}, l.glow); anim(b, "y", 0, 0.6, 500, { pingPong: true, easing: "easeInOutSine" }); }
      pump();
    }
    function pump() {
      if (E.busy) return;
      E.req.delete(E.at);
      if (!E.req.size) { if (!E.open) arrive(E.at); return; }
      const ks = Array.from(E.req); let ahead = ks.filter((k) => (k - E.at) * E.dir > 0);
      if (!ahead.length) { E.dir = -E.dir; ahead = ks.filter((k) => (k - E.at) * E.dir > 0); }
      if (!ahead.length) return;
      const next = ahead.sort((a, b) => Math.abs(a - E.at) - Math.abs(b - E.at))[0];
      const tok = ++E.tok; E.busy = true; E.target = next;
      const crosses = (Math.min(E.at, next) <= ROOTS && Math.max(E.at, next) >= ROOTS);
      E.deadline = now() + (E.open ? 1100 : 0) + (crosses ? 2300 : 0) + moveMs(E.at, next) + DWELL + 5000;
      const go = () => {
        if (E.tok !== tok) return;
        const ms = moveMs(E.at, next), from = PODY(E.at), to = PODY(next);
        if (crosses) lid(true);
        const startGo = () => {
          if (E.tok !== tok) return;
          glide(POD, "y", from, to, ms, "easeInOutSine");
          const r0 = 90 - EV.stops[E.at][2], r1 = 90 - EV.stops[next][2];
          let d = ((r1 - r0) % 360 + 540) % 360 - 180;
          glide(TURN, "ry", r0, r0 + d, ms, "easeInOutSine");                    // (only the visible shell turns)
          const h = loopSound("ng_lift_hum.mp3", 0, 1.5, 0, 0.5, 4000, hum);
          later(ms, () => {
            h.remove(); if (E.tok !== tok) return;
            E.at = next; E.req.delete(next); E.target = undefined;
            if (next !== ROOTS) lid(false);
            arrive(next);
            later(DWELL, () => { if (E.tok !== tok) return; E.busy = false; if (E.req.size) { doors(false, E.at); later(1100, pump); } });
          });
        };
        if (crosses && E.at !== ROOTS) later(2300, startGo); else startGo();
      };
      if (E.open) { doors(false, E.at); later(1100, go); } else go();
    }
    // SELF-HEALING (Spire v33): every busy spell has a deadline; if a step was ever lost the pod snaps clean at the floor it was going to
    function heal(why) {
      if (!E.busy || now() < E.deadline) return false;
      const k = E.target !== undefined ? E.target : E.at, y = PODY(k);
      E.tok++; E.busy = false; E.at = k; E.target = undefined; E.heals++;
      glide(POD, "y", y, y, 1); resync(POD, "y"); lid(k === ROOTS); arrive(k);
      hostMsg("ELEVATOR HEALED AT " + EV.stops[k][0].toUpperCase() + " (" + why + ")");
      return true;
    }
    every(3000, () => { if (heal("watchdog")) pump(); });
    lid(true); doors(true, E.at);

    // ==========================================================
    // ROOST RUSH (the cave game)
    // ==========================================================
    const ARENA = el("m-group", { x: AC[0], z: AC[1] }, STAGE);
    const PADY = CF - A.pad_top * A.pad_s;
    // v9: the four diagonal pads are the CREW PADS (each sits wholly in its crew's quarter) and glow in the crew's colour.
    // Neighbouring pads overlap, so each sits at its own height (axis pads +0, crew pads +6 cm, the middle one +12 cm): no flicker.
    const PET = A.petals.map(([x, z, a]) => {
      const dx = x - AC[0], dz = z - AC[1], mid = Math.hypot(dx, dz) < 3, axis = !mid && (Math.abs(dx) < 3 || Math.abs(dz) < 3);
      const crew = mid || axis ? null : CREWS.find((c) => Math.sign(dx) === CREW_SIDE[c][0] && Math.sign(dz) === CREW_SIDE[c][1]);
      const y0 = PADY + (mid ? 0.12 : crew ? 0.06 : 0);
      const g = el("m-group", { x: dx, y: y0, z: dz, ry: a }, ARENA);
      model(crew ? "own_pad_" + crew : "own_pad", S3(A.pad_s), g);
      // v10: the JOIN BOXES (the Spire's team slab): three invisible boxes 8 cm proud of the pad's top, inside its round edge.
      // Standing on them is what picks your crew - they fire every 90 ms while you stand there.
      const TOP = A.pad_top * A.pad_s, R = 0.93 * A.pad_s, jg = el("m-group", { y: TOP + 0.08 - 0.15 }, g);
      const join = [pad({ width: 1.414 * R * 0.98, height: 0.3, depth: 1.414 * R * 0.98 }, jg),
        pad({ width: 1.78 * R, height: 0.3, depth: 0.9 * R }, jg), pad({ width: 0.9 * R, height: 0.3, depth: 1.78 * R }, jg)];
      join.forEach((j) => j.setAttribute("collision-interval", "90"));
      return { g, y0, crew, jg, join, col: colModel("own_pad_col", S3(A.pad_s), g) };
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
    // v11g HOW TO PLAY (owner: "how do i play this game in the basement im confused"): the rules in five gold lines, floating where you
    // arrive - over the top of the rope ramp and past the Updraft's landing - each facing the way you walk in
    function howTo(x, z, faceX, faceZ) {
      const ry = (Math.atan2(faceX, faceZ) * 180) / Math.PI, g = el("m-group", { x, y: CF + 2.0, z, ry }, STAGE), b = el("m-group", {}, g);
      anim(b, "y", -0.12, 0.12, 4200, { pingPong: true, easing: "easeInOutSine" });
      model("wd_roostrush", Object.assign({ y: 3.9 }, S3(0.62)), b);
      ["wd_rr1", "wd_rr2", "wd_rr3", "wd_rr4", "wd_rr5"].forEach((w, i) => model(w, Object.assign({ y: 2.75 - i * 0.55 }, S3(0.27)), b));
    }
    { const T = [17.7, 37.3], d = [17.7 - 70, 37.3 + 20], L = Math.hypot(d[0], d[1]), u = [d[0] / L, d[1] / L];
      howTo(T[0] + u[0] * 5, T[1] + u[1] * 5, -u[0], -u[1]); }
    if (D.UPD) { const Lp = D.UPD.path[D.UPD.path.length - 1], v = [AC[0] - Lp[0], AC[1] - Lp[2]], L = Math.hypot(v[0], v[1]), u = [v[0] / L, v[1] / L];
      howTo(Lp[0] + u[0] * 6, Lp[2] + u[1] * 6, -u[0], -u[1]); }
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

    // v10 ROOST SEATS (musical chairs): every lit roost has a few SEATS. The first players to land on it take them (a touch box on its cap,
    // Spire-style); when its seats are taken it goes DARK - find another. Hopping on the spot keeps your seat (1.5 s grace).
    // At the drop only seated players are safe, so there are always fewer seats than players (gliding there fast is the skill).
    function seatsTaken(pc) { const t = now(); let n = 0; pc.claims.forEach((c, id) => { const p = P.get(id); if (p && p.st === "in" && (!c.left || t - c.left < 1500)) n++; }); return n; }
    function seatLook(pc) { if (!pc.lit) return; const full = seatsTaken(pc) >= pc.seats; if (full !== pc.full) { pc.full = full; pc.lit.setAttribute("src", url(full ? "own_perch" : "own_perch_lit")); if (full) sfx("ng_tick.mp3", pc.x, CF + 3, pc.z, 0.5); } }
    function seated(pc) {   // ids holding this roost's seats right now (first come, first served)
      const t = now(), L = [];
      pc.claims.forEach((c, id) => { const p = P.get(id); if (p && p.st === "in" && (!c.left || t - c.left < 1000)) L.push([c.at, id]); });
      return L.sort((a, b) => a[0] - b[0]).slice(0, pc.seats).map((x) => x[1]);
    }
    function perchUp(pc, lit, seats) {
      pc.up = true; glide(pc.g, "y", PERCH_LO, PERCH_HI, 1500, "easeOutBack");
      if (lit) { pc.lit = model("own_perch_lit", S3(A.perch_s), pc.g); pc.base.setAttribute("visible", "false");
        pc.seats = seats || CAP; pc.claims = new Map(); pc.full = false;
        pc.pad = colModel("own_perch_col", S3(A.perch_s), pc.g);
        const R = A.perch_r * 0.92, jg = el("m-group", { y: CAP_TOP + 0.06 - 0.15 }, pc.g);
        pc.box = [pad({ width: 1.414 * R, height: 0.3, depth: 1.414 * R }, jg), pad({ width: 1.8 * R, height: 0.3, depth: 0.85 * R }, jg), pad({ width: 0.85 * R, height: 0.3, depth: 1.8 * R }, jg)];
        pc.jg = jg;
        const touch = (e) => { const id = e.detail && e.detail.connectionId; if (typeof id !== "number") return;
          const p = pl(id); if (p.st !== "in") return; const c = pc.claims.get(id);
          if (!c || (c.left && now() - c.left > 1500)) pc.claims.set(id, { at: now(), left: 0 }); else c.left = 0;
          p.perch.set(pc.i, 1); p.roosted = now(); seatLook(pc); };
        const off = (e) => { const id = e.detail && e.detail.connectionId; if (typeof id !== "number") return; const c = pc.claims.get(id); if (c) c.left = now();
          const p = P.get(id); if (p) p.perch.delete(pc.i); later(1600, () => seatLook(pc)); seatLook(pc); };
        pc.box.forEach((b) => { b.setAttribute("collision-interval", "90"); on(b, "collisionstart", touch); on(b, "collisionmove", touch); on(b, "collisionend", off); }); }
      else pc.pad = colModel("own_perch_col", S3(A.perch_s), pc.g);
    }
    function perchDown(pc) {
      if (!pc.up) return; pc.up = false; glide(pc.g, "y", PERCH_HI, PERCH_LO, 1800, "easeInCubic");
      if (pc.lit) { pc.lit.remove(); pc.lit = null; pc.base.removeAttribute("visible"); }
      if (pc.pad) { pc.pad.remove(); pc.pad = null; P.forEach((p) => p.perch.delete(pc.i)); }
      if (pc.jg) { pc.jg.remove(); pc.jg = null; pc.box = null; } pc.claims = new Map(); pc.full = false;
    }
    let floorDown = false;
    function floorDrop(down) {
      floorDown = down;
      PET.forEach((pt, k) => later(k * 60, () => glide(pt.g, "y", down ? pt.y0 : pt.y0 - 16, down ? pt.y0 - 16 : pt.y0, down ? 1100 : 2600, down ? "easeInQuad" : "easeInOutSine")));
      if (down) { PET.forEach((pt) => { pt.col.setAttribute("y", "-400"); pt.jg.setAttribute("x", "9999"); }); P.forEach((p) => (p.padAt = -1)); }
      else later(2700, () => { if (!floorDown) PET.forEach((pt) => { pt.col.setAttribute("y", "0"); pt.jg.setAttribute("x", "0"); }); });
    }
    function play() {
      stopGame(true);
      G.ph = "lobby"; G.n++; G.round = 0; G.elim = []; G.crews = {}; G.pts = {}; G.result = null;
      P.forEach((p) => { p.st = "none"; p.crew = null; p.pick = null; p.perch.clear(); mark(p, null); sign(p, null); });
      boardWord("wd_crews"); boardNum(null);
      return "ROOST RUSH - CREWS OPEN: STAND ON A COLOURED LILY PAD IN THE CAVE TO JOIN THAT CREW (RED, TEAL, MUSTARD OR CREAM) - YOUR CREW MOTH APPEARS OVER YOUR HEAD. THEN start";
    }
    function start() {
      if (G.ph === "idle" && !G.rematch) { play(); phaseLater(1600, () => hostMsg(start())); return "OPENING CREWS - STARTING IN A MOMENT (STAND ON A COLOURED LILY PAD)"; }
      if (G.ph !== "lobby") return "ALREADY RUNNING";
      CREWS.forEach((c) => { G.crews[c] = []; G.pts[c] = 0; });
      P.forEach((p) => {
        let c = null;
        if (G.rematch) c = G.rematch[p.id] || null;
        else if (joined(p)) c = p.pick;
        else if (onPad(p) && p.padCrew) c = p.padCrew;                         // standing still on a crew pad since before the crews opened
        else if (p.t && now() - p.t < 4000 && inArena(p)) c = crewOf(p.x, p.z);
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
      // seats: always fewer than the players still up (a quarter go each round); alone, one seat and a shrinking clock
      const n = alive().length, S = n <= 1 ? 1 : clamp(Math.floor(n * 0.75), 1, n - 1), K = clamp(Math.ceil(S / CAP), 1, PERCH.length);
      const order = PERCH.slice().sort(() => rnd() - 0.5).slice(0, K);
      order.forEach((pc, i) => { const seats = Math.floor(S / K) + (i < S % K ? 1 : 0); later(i * 70, () => { perchUp(pc, true, seats); moths(pc.x, CF + 2, pc.z, 2); }); });
      boardWord("wd_find"); boardNum(S);
      const W = Math.round(FIND_MS[0] + (FIND_MS[1] - FIND_MS[0]) * clamp((G.round - 1) / 6, 0, 1));
      for (let s = Math.ceil(W / 1000); s >= 1; s--) phaseLater(W - s * 1000, () => sfx("ng_tick.mp3", AC[0], CF + 10, AC[1], 0.7));
      phaseLater(W, dropPhase);
    }
    function dropPhase() {
      G.ph = "drop"; boardWord("wd_drop"); boardNum(null);
      const lit = PERCH.filter((pc) => pc.lit), SEAT = new Set();
      lit.forEach((pc) => seated(pc).forEach((id) => SEAT.add(id)));
      const out = [], safe = [];
      alive().forEach((p) => (SEAT.has(p.id) ? safe : out).push(p));
      floorDrop(true); sfx("ng_drop.mp3", AC[0], CF + 3, AC[1], 0.9);
      safe.forEach((p) => { p.safeN++; G.pts[p.crew] = (G.pts[p.crew] || 0) + 1; sign(p, "wd_safe", 3000); });
      out.forEach((p) => { p.st = "out"; mark(p, null); sign(p, "wd_out", 6000); });
      later(400, () => sfx("ng_safe.mp3", AC[0], CF + 3, AC[1], 0.6));
      CREWS.forEach((c) => { if ((G.crews[c] || []).length && !crewAlive(c) && !G.elim.includes(c)) G.elim.push(c); });
      const left = CREWS.filter((c) => crewAlive(c) > 0), started = CREWS.filter((c) => (G.crews[c] || []).length);
      hostMsg("DROP! ROUND " + G.round + ": " + safe.length + " SAFE, " + out.length + " OUT - " + left.map((c) => c.toUpperCase() + " " + crewAlive(c)).join(", "));
      phaseLater(EXIT_MS, () => {
        floorDrop(false); PERCH.forEach(perchDown);
        const one = started.length > 1 && left.length <= 1;              // (one crew / one player: play on - how many rounds can you last?)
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
        if (onPad(p) || now() - (p.padT || 0) < 1500) return;                        // standing on a pad: the pad decides
        if (inArena(p) && p.y > CF - 1) { const c = crewOf(p.x, p.z); if (c !== p.pick) { p.pick = c; mark(p, c); } }
        else if (p.pick && now() - (p.padT || 0) > 20000) { p.pick = null; mark(p, null); }
      },
    };
    // v10: the LILY PADS THEMSELVES pick your crew (a touch, like the roosts) - no position tracking needed,
    // and touching one when nothing is running opens the crews by itself. You hear a chime and see your crew over your head.
    const onPad = (p) => p.padAt >= 0 && p.padAt !== undefined;
    const joined = (p) => !!p.pick && ((p.t && now() - p.t < 4000 && inArena(p)) || onPad(p) || now() - (p.padT || 0) < 20000);
    PET.forEach((pt, k) => {
      const wx = AC[0] + Number(pt.g.getAttribute("x")), wz = AC[1] + Number(pt.g.getAttribute("z"));
      const touch = (e) => { const id = e.detail && e.detail.connectionId; if (typeof id !== "number" || REMOTES.has(id)) return;
        const p = pl(id); p.padT = now(); p.padAt = k; p.padCrew = pt.crew;
        if (G.ph === "idle" && !G.rematch) hostMsg(play());
        if (G.ph !== "lobby") return;
        if (G.rematch) { const c = G.rematch[p.id]; if (c && p.pick !== c) { p.pick = c; mark(p, c); } return; }
        const fresh = p.t && now() - p.t < 1500;
        if (!fresh) { p.x = wx; p.y = CF; p.z = wz; moveMark(p); moveSign(p); }          // no live position: show it over the pad
        const c = pt.crew || (fresh ? crewOf(p.x, p.z) : null);
        if (!c || c === p.pick) return;
        p.pick = c; mark(p, c); sign(p, "wd_" + c, 2500); sfx("ng_safe.mp3", wx, CF + 1, wz, 0.5);
      };
      const off = (e) => { const id = e.detail && e.detail.connectionId; if (typeof id !== "number") return; const p = P.get(id); if (p && p.padAt === k) { p.padAt = -1; p.padT = now(); } };
      pt.join.forEach((j) => { on(j, "collisionstart", touch); on(j, "collisionmove", touch); on(j, "collisionend", off); });
    });
    every(1000, () => { if (G.ph === "lobby") { const n = {}; CREWS.forEach((c) => (n[c] = 0)); P.forEach((p) => { if (joined(p)) n[p.pick]++; else if (onPad(p) && p.padCrew) n[p.padCrew]++; }); boardNum(CREWS.reduce((s, c) => s + n[c], 0)); G.lobby = n; } });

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
      if (c === "zones") { const a = String(parts[1] || "").toLowerCase(); ZONING = a === "on" ? true : a === "off" ? false : !ZONING; zonePaint(); return ZONING ? "ZONES ON - THE TRUNK AND CAVE ONLY SHOW TO PLAYERS IN THEM (FASTER)" : "ZONES OFF - EVERYONE SEES EVERYTHING"; }
      if (c === "sky") { const a = String(parts[1] || "").toLowerCase(); nightSky(a === "on" ? true : a === "off" ? false : !NIGHT); return NIGHT ? "NIGHT SKY ON" : "NIGHT SKY OFF - DAYLIGHT"; }
      if (c === "sound") {
        const a = String(parts[1] || "").toLowerCase(), b = String(parts[2] || "").toLowerCase();
        const cats = Object.keys(SND_CATS).concat(["effects"]);
        if (cats.includes(a)) { const on = b === "on" ? true : b === "off" ? false : MUTE.has(a); if (on) MUTE.delete(a); else MUTE.add(a); soundRefresh(); return "SOUND " + a.toUpperCase() + (on ? " ON" : " OFF"); }
        SOUND = a === "on" ? true : a === "off" ? false : !SOUND; soundRefresh();
        return SOUND ? "SOUND ON" + (MUTE.size ? " (MUTED: " + Array.from(MUTE).join(", ").toUpperCase() + ")" : "") : "ALL SOUND OFF"; }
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
        elevator: EV.stops[E.at][0], liftBusy: E.busy, lit: BR.filter((b) => b.lit).length, lite: G.lite, night: NIGHT, zones: ZONING, sound: SOUND, mute: Array.from(MUTE), music: G.music,
        inRooms: ZSET.r.size, inCave: ZSET.c.size, tracked: P.size };
    }
    function players() { return Array.from(P.values()).filter((p) => p.crew || p.pick).map((p) => [p.id, p.crew || p.pick || "", p.st, p.safeN]); }
    function left(id) { const p = P.get(id); if (!p) return; mark(p, null); sign(p, null); if (p.st === "in") p.st = "out"; ZKNOWN.delete(id); ZSET.r.delete(id); ZSET.c.delete(id); ZSET.t.delete(id);
      BR.forEach((b) => b.on.delete(id)); if (G.ph === "idle") P.delete(id); }
    function dispose() { clearPhase(); }
    return { command: cmd, game, players, left, dispose, skyFits, _test: { BR, E, request, sing, LAND, PET, PERCH, G, P, lid: () => lidOpen } };
  }
