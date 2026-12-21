    // v11i THE CAVE RAID (owner: "this game wont work anyways ... we should play this game. the game from the ice castle ... reskin it to fit
    // the nightglyder theme"). The ice castle's raid, ported whole: same rules, same attacks, same remote. Changes for the tree:
    //  - the arena opens on the cave floor (D.RAID.c), not out of a castle's Great Hall (nothing to hide, no crown to lift)
    //  - THE CORRUPTED ROOT GUARDIAN (Meshy, made for this): a root titan on a root mound, floating root fists; thorns, not ice spikes
    //  - no song yet (owner: "remove the tangled song from it until i give you a new one"); its sounds stay
    //  - the invisible wall only goes up when the fight starts, so people can walk in while it is boarding
    const RAID_AT = D.RAID, RAID_HIDE = [], bedHold = () => {};
    // ================================================================ THE RAID: THE CRYSTAL EMPRESS
    // START: the top of the castle opens. The keep's crown lifts into the sky, the Great Hall's floor blooms out into a 206 m disc of ice
    // ringed with great blades, the Empress rises through the middle and 108 ice platforms take to the air in four rings 42-84 m out, so she is seen whole.
    // EVERY landable surface is an invisible solid pad that reports who touches it (the Spire's lifts / Emberhold's floor):
    //   the floor (16 pads)  = ice spikes once armed: touch it = FROZEN        every platform (its own pad, riding with it) = safe
    //   a frozen friend's gold roof = stand 2 s to free them                    the beacon's gold step = frees everyone
    // Her body, hands, banners and tablets can't be stood on (collide off) and an invisible wall 60 m high rings the arena.
    // Colours mean one thing each:  RED = about to shatter, get off   GOLD = stand on it to charge a lance (more people = faster)
    // No coloured danger tiles: SHE shows what's coming - a frost-charged fist hanging over a platform, icicles forming in the sky over
    // others, an arm drawn back for a sweep, frost rising from the floor (FROST WAVE: climb high). GOLD platforms (with gold arrows over
    // them) charge lances; her fist, after a slam, can be stood on to hurt her. ICE WISPS hunt players on platforms - one touch freezes.
    // A frozen player stands in an ice cell with FROZEN over it (and "YOU ARE TANGLED" inside, which only they see).
    const RAID = (function () {
      const DIFFS = {
        easy:   { every: 9.0, warn: 4.5, frac: 0.14, speed: 0.8, hp: 1.9, lit: 1.3, beacon: 40, nova: 75, novaWarn: 9.0, wisps: 0.5, wspeed: 2.6, storms: 0, regen: 6.0 },
        normal: { every: 7.5, warn: 3.6, frac: 0.20, speed: 1.0, hp: 2.6, lit: 1.0, beacon: 55, nova: 55, novaWarn: 7.5, wisps: 0.8, wspeed: 3.2, storms: 1, regen: 7.0 },
        hard:   { every: 6.0, warn: 3.0, frac: 0.27, speed: 1.2, hp: 3.3, lit: 0.85, beacon: 70, nova: 45, novaWarn: 6.5, wisps: 1.1, wspeed: 3.8, storms: 1, regen: 8.5 },
        brutal: { every: 4.8, warn: 2.5, frac: 0.34, speed: 1.4, hp: 4.2, lit: 0.7, beacon: 90, nova: 38, novaWarn: 5.5, wisps: 1.4, wspeed: 4.4, storms: 2, regen: 10.0 } };
      // the platform rings: kind (size), how many, radius, first angle, height band, how far each may wander (along / across the ring)
      // (THE BIG ARENA) the platforms sit FAR out - 42 to 84 m from her - so the whole Empress, fists and all, is in view without looking up:
      // the middle of the arena is hers alone, open spike-floor between her and the raiders
      // STADIUM SEATING: the inner ring is low and each ring out is higher, so every raider looks OVER the rings in front at her, level with her
      const RINGS = [{ kind: "a", n: 18, r: 42, a0: 0, ylo: 4.5, yhi: 10, wt: 1.4, wr: 1.2, up: [4.5, 6] },
                     { kind: "b", n: 24, r: 56, a0: 7.5, ylo: 8, yhi: 15, wt: 1.4, wr: 1.4, up: [8, 10] },
                     { kind: "c", n: 30, r: 70, a0: 3, ylo: 12, yhi: 20, wt: 1.4, wr: 1.5, up: [12, 14] },
                     { kind: "d", n: 36, r: 84, a0: 5, ylo: 16, yhi: 25, wt: 1.4, wr: 1.6, up: [16, 18] }];
      // BOARDING: every platform starts FLUSH with the floor - just walk onto one. When the spikes are 10 s away they all
      // rise together (to the "up" heights, ~2.2 m/s) carrying whoever is on them; then they start wandering their full bands.
      const BOARD_Y = 0.0, RISE_V = 2.8;
      const HW = { a: 4.6, b: 5.0, c: 5.0, d: 4.8 };
      const ARENA = 100, BOARD_MS = 45000, ARM_MS = 10000;
      const FIST_REST = (3.9 * 6.0 / 4.6 + 0.25) * 1.9 - 1.95, VULN_MS = 4000, CHARGE_S = 3, RELIGHT_MS = 4000, THAW_MS = 2000, GRACE_MS = 8000, ARM_GRACE = 1500;
      const BS = 1.9, BK = BS / 1.25, HAND_S = 6.0, HK = BK * HAND_S / 4.6, BODY_S = RAID_AT.body_s, BODY_Y = RAID_AT.body_y, HEART = RAID_AT.heart, BEACON = [0, 7, 35];
      const PAD_MS = 250, FLOOR_MS = 400;
      const BAN_SPOTS = [45, 135, 225, 315], TAB_SPOTS = [0, 90, 180, 270], BAN_R = 96, BAN_Y = 27, BAN_S = 1.6, TAB_R = 95;      // banners and tablets out at the big rim
      const BANNERS = ["board", "spikes", "fight", "nova", "wisps", "storm", "beacon", "last", "revived", "rage", "win", "lost", "fold", "slam", "swipe", "sweep", "crowd", "rain", "fist"];
      // ...and once the fight is on, four more banners stand round HER, low, facing out - every raider is looking at her, so the warning is right in front of them
      const CEN_SPOTS = [45, 135, 225, 315], CEN_R = 26, CEN_Y = 9, CEN_S = 1.0;
      // a banner that matters more is not covered by a smaller one while it is still up (a lance hit never hides FIST SLAM)
      const BAN_PRI = { fight: 0, board: 0, fist: 2, slam: 2, swipe: 2, sweep: 2, crowd: 2, rain: 2, wisps: 2, beacon: 2, revived: 2, nova: 3, storm: 3, rage: 3, last: 3, spikes: 4, win: 5, lost: 5, fold: 5 };
      let R = null, LAST = null, DIFF = "normal", SFX = true, RULES = null;
      const D = () => DIFFS[DIFF], R0 = Math.random, rand = (a, b) => a + R0() * (b - a), pick = (A) => A[Math.floor(R0() * A.length)];
      const ease = (u) => -(Math.cos(Math.PI * u) - 1) / 2, clamp = (v, a, b) => Math.max(a, Math.min(b, v));
      const shuffle = (A) => { A = A.slice(); for (let i = A.length - 1; i > 0; i--) { const j = Math.floor(R0() * (i + 1)); [A[i], A[j]] = [A[j], A[i]]; } return A; };
      // (sound effects are shared by everyone: at most 8 playing at once, and the same sound never stacks within 0.35 s - a 90-player raid can fire
      // dozens a second, and every one is a new audio source on every player's machine. The big moments always play: they push out the oldest.)
      const SFX_LIVE = [], SFX_LAST = {}, SFX_BIG = { "df_win.mp3": 1, "df_go.mp3": 1, "df_whiteout.mp3": 1, "df_wind.mp3": 1 };
      const sfx = (f, vol) => { if (!SFX || !R) return; const t = now();
        for (let i = SFX_LIVE.length - 1; i >= 0; i--) if (!SFX_LIVE[i].a.parentNode || t > SFX_LIVE[i].end) SFX_LIVE.splice(i, 1);
        if (!SFX_BIG[f] && t - (SFX_LAST[f] || -1e9) < 350) return;
        if (SFX_LIVE.length >= 8) { if (!SFX_BIG[f]) return; const o = SFX_LIVE.shift(); if (o.a.parentNode) o.a.remove(); }
        SFX_LAST[f] = t; const a = el("m-audio", { src: url(f), y: 14, loop: "false", volume: vol || 1, "start-time": Math.round(t) }, R.G); SFX_LIVE.push({ a, end: t + 6000 }); later(6000, () => a.remove()); };
      const PAD = (attrs, parent, ms) => el("m-cube", Object.assign({ collide: "true", "cast-shadows": "false", color: "#000000", opacity: 0 }, ms ? { "collision-interval": ms } : {}, attrs), parent);      // as Emberhold's floor pads: opacity 0, never visible="false"
      const cid = (e) => { const d = e && e.detail, id = d && d.connectionId; return (id === undefined || id === null || REMOTES.has(id)) ? null : id; };
      const lpos = (e) => { const p = e && e.detail && e.detail.position; return p && typeof p.x === "number" && !isNaN(p.x) ? [p.x, typeof p.y === "number" ? p.y : 0, typeof p.z === "number" ? p.z : 0] : [0, 0, 0]; };
      const listen = (node, f) => { ["collisionstart", "collisionmove", "collisionend"].forEach((ev) => on(node, ev, (e) => { if (!R) return; const id = cid(e); if (id !== null) f(ev === "collisionend" ? "end" : ev === "collisionstart" ? "start" : "move", id, lpos(e), e); })); };
      const stageMul = () => (R.stage === 3 ? 1.3 : R.stage === 2 ? 1.15 : 1);

      // ---------------------------------------------------------------- platform positions (script time): home + wander offset, turned to its angle
      // where a looping ping-pong m-attr-anim has it at time t (the same maths Otherside uses, pauses at both ends included)
      function loopAt(M, t) {
        if (t < M.t0) return M.a; let r = ((t - M.t0) % M.D) / M.D; const dr = clamp(M.dl / M.D, 0, 0.5);
        if (r < dr / 2) r = 0; else if (r > 0.5 - dr / 2 && r < 0.5 + dr / 2) r = 1; else if (r > 1 - dr / 2) r = 0;
        else r = r > 0.5 ? 1 - (r - 0.5 - dr / 2) * 2 / (1 - dr * 2) : (r - dr / 2) * 2 / (1 - dr * 2);
        return M.a + (M.b - M.a) * ease(r);
      }
      const val = (p, k, t) => { if (p.mot && p.mot[k]) return (k === "oy" ? p.oy : 0) + loopAt(p.mot[k], t); const L = p.leg; if (!L || L.k !== k) return p[k]; return L.from + (L.to - L.from) * ease(clamp((t - L.t0) / L.dur, 0, 1)); };
      function ppos(p, t, lx, lz) {
        const ox = val(p, "ox", t) + (lx || 0), oz = val(p, "oz", t) + (lz || 0), c = Math.cos(p.a * Math.PI / 180), s = Math.sin(p.a * Math.PI / 180);
        return [p.hx + ox * c + oz * s, val(p, "oy", t), p.hz - ox * s + oz * c];
      }
      const ATTR = { ox: "x", oy: "y", oz: "z" };

      // ---------------------------------------------------------------- the players: every pad reports to here
      function player(id) {
        let q = R.P.get(id);
        if (!q) { q = { id, st: R.ph === "fight" ? "in" : "new", grace: now() + 4000, plat: -1, platAt: 0, lx: 0, lz: 0, x: 0, y: 0, z: 0, seen: 0, dmg: 0, rescues: 0, revs: 0, deaths: 0, cell: null }; R.P.set(id, q); }
        q.seen = now(); if (q.st === "spec" && R.ph === "fight") { q.st = "in"; q.grace = now() + ARM_GRACE; }        // a spectator who steps into the fight is a raider
        return q;
      }
      function onFloor(kind, id, P, cx, cz) {
        if (kind === "end") return; const t = now(), q = player(id); q.x = cx + P[0]; q.z = cz + P[2]; q.y = 0; q.plat = -1; q.surf = null; q.last = null; q.posAt = t; q.posSrc = null;
        if (R.ph !== "fight") return;
        if (q.st === "in" && R.armed && t > q.grace) freeze(q, null, q.x, q.z);
        else if (q.st === "in" && (!q.liftAt || t - q.liftAt > 20000)) {        // on the floor but still safe (just freed, missed the lift, just arrived): an ice lift
          q.liftAt = t; const d = lift(q.x, q.z, 0); q.grace = Math.max(q.grace, t + d + 2000); }
          // (safe for the ride + 2 s, and one lift per 20 s: before, each lift gave 7 s more safety than the wait for the next one, so someone who
          // ignored the lift could walk the spike floor forever)      // rises under them at once and carries them up beside a platform
        else if (q.st === "dead" && (!q.cell || q.cell.p || (q.cell.y < 0.5 && Math.hypot(q.x - q.cell.x, q.z - q.cell.z) > 3) || q.cell.y >= 0.5)) cellAt(q, null, q.x, q.z);       // out of the cell: it closes round them again
      }
      function onPlat(p, kind, id, P) {
        const q = player(id), t = now();
        if (kind === "end") { if (q.surf === p.on) q.surf = null; return; }     // (a moving platform can drop out from under your feet for a moment: "end" only clears the strict flag)
        if ((kind === "start" || q.surf !== p.on) && q.st === "in" && R.ph === "fight" && q.grace > t + 1000) q.grace = t + 1000;
        // (safe time after a rescue or a lift ends a second after you land on a platform: nobody stands in a slam untouched)
        p.on.set(id, t); q.plat = p.i; q.surf = p.on; q.last = p.on;      // ON from collisionstart until collisionend - standing still sends no events, and still counts
        q.platAt = t; q.lx = P[0]; q.lz = P[2]; const w = ppos(p, t, P[0], P[2]); q.x = w[0]; q.y = w[1]; q.z = w[2]; q.posAt = t; q.posSrc = p;
        if (q.st === "dead" && (!q.cell || q.cell.p !== p || Math.hypot(P[0] - q.cell.x, P[2] - q.cell.z) > 3)) cellAt(q, p, P[0], P[2]);
      }

      // ---------------------------------------------------------------- the raid's song (as Gravity Well's FOLLOW music): when the raid starts, every
      // player in the game gets a personal speaker, "visible-to" them alone (nobody else even loads it), kept a few metres over their head wherever
      // they go - boarding, on a platform, gliding, frozen in a cell, or watching from the ground. A position probe 400 m wide finds everyone.
      const SONG_FILE = "ic_raid_song3.mp3", SONG_VIDEO = "https://cdn.jsdelivr.net/gh/dinopawnz/icecastle@main/ic_raid_song2.mp4", SONG_MS = 221700, MUS = { on: false, pct: 100, tok: 0, mode: "bed" };
      const musVol = () => String(Math.round(MUS.pct / 100 * 1000) / 1000);
      function musicOn() {
        musicOff(0); if (!R || !MUS.on) return;
        const M = R.mus = { g: el("m-group", {}, R.G), ears: new Map(), t0: Math.round(now()), tok: ++MUS.tok, v: null };
        bedHold(true);                                 // the castle's music goes quiet while the raid's plays
        if (MUS.mode === "bed") {                      // EXACTLY AS GRAVITY WELL'S MUSIC BED: plain looping speakers, one high over her and six round the arena,
          M.vmode = true; M.follow = true;               // + (as Gravity Well's SONG, mode "follow") a personal speaker over every player, wherever they are on the map
          M.spk = [[0, 26, 0], [0, 14, 66], [66, 14, 0], [0, 14, -66], [-66, 14, 0]].map(([x, y, z]) =>      // one over her + backups on all four sides of the arena
             el("m-audio", { src: url(SONG_FILE), x, y, z, loop: "true", volume: musVol(), "start-time": M.t0 }, M.g));
          followEars(now()); return;
        }
        if (MUS.mode === "video") {                    // AS GRAVITY WELL DOES IT (its standard mode): the song is the soundtrack of one tiny black video hidden high over
          // the arena. Otherside plays a video's sound as media audio, not as a sound out in the world, so everybody hears it the same wherever they are -
          // on a platform, flying, falling, frozen in a cell or watching from the hall. Served by jsDelivr, like Gravity Well's.
          // (encoded exactly like Gravity Well's gw_song2.mp4: 64 x 64, 5 fps, H.264 Constrained Baseline, AAC stereo; played once through, then a fresh
          // copy starts - not looped - just as Gravity Well plays its song)
          const play = () => { if (R && R.mus === M) { if (M.v) M.v.remove(); M.v = el("m-video", { src: SONG_VIDEO, y: 70, width: 0.05, height: 0.05, loop: "false", volume: musVol(), "start-time": Math.round(now()) }, M.g); later(SONG_MS + 300, play); } };
          M.vmode = true; play(); return;
        }
        R.pos.forEach((p, id) => earAt(M, id, p[0], p[1] + 3, p[2]));                   // FOLLOW mode (the backup): a personal speaker over each player's head
      }
      function watchAll() {                            // one wide probe for the whole raid: where everyone is (the speakers follow it; the instant start uses it)
        const pr = el("m-position-probe", { range: 400, interval: 500 }, R.G), RR = R;
        const onP = (e) => { const d = e.detail || {}, id = d.connectionId; if (R !== RR || id === undefined || id === null || REMOTES.has(id)) return;
          const p = d.elementRelative && d.elementRelative.position; if (!p || typeof p.x !== "number" || isNaN(p.x)) return; const q = [p.x, p.y || 0, p.z || 0];
          R.pos.set(id, q); R.posAt.set(id, now()); if (R.mus && !R.P.has(id)) earAt(R.mus, id, q[0], q[1] + 3, q[2]); };
        on(pr, "positionenter", onP); on(pr, "positionmove", onP);
        on(pr, "positionleave", (e) => { const d = e.detail || {}; if (R !== RR) return; R.pos.delete(d.connectionId); if (R.mus) earDrop(R.mus, d.connectionId); });
      }
      function earAt(M, id, x, y, z) {
        // ONE speaker per player for the whole raid, only ever moved - never re-made: every new speaker makes the player's game load and start the
        // whole song again, and making one each time somebody changed platform dragged the frame rate down further and further
        if (M.vmode && !M.follow) return;
        let a = M.ears.get(id); const r = (v) => Math.round(v * 100) / 100;
        if (a && !a.parentNode) { M.ears.delete(id); a = null; }
        if (!a) { const n = el("m-audio", { src: url(SONG_FILE), x: r(x), y: r(y), z: r(z), loop: "true", volume: musVol(), "start-time": M.t0, "visible-to": String(id) }, M.g); n._p = [x, y, z]; M.ears.set(id, n); return; }
        const o = a._p; if (Math.hypot(x - o[0], y - o[1], z - o[2]) > 4) { a.setAttribute("x", r(x)); a.setAttribute("y", r(y)); a.setAttribute("z", r(z)); a._p = [x, y, z]; }
      }
      function followEars(t) {                         // each player's speaker sits 3 m over where the game last saw them: a platform (riding it), a cell, the floor, a lift
        const M = R && R.mus; if (!M || !M.follow) return; const seen = new Set();
        R.P.forEach((q) => { if (REMOTES.has(q.id) || !q.seen) return; seen.add(q.id);
          let w;                                                     // where their own pad last felt them (on a platform: that spot, carried along with it)
          if (q.cell) w = q.cell.p && !q.cell.p.gone ? ppos(q.cell.p, t, q.cell.x, q.cell.z) : [q.cell.x, q.cell.y || 0, q.cell.z];
          else if (q.posSrc && !q.posSrc.gone && q.last === q.posSrc.on) w = ppos(q.posSrc, t, q.lx || 0, q.lz || 0);
          else if (typeof q.x === "number") w = [q.x, q.y || 0, q.z]; else return;
          earAt(M, q.id, w[0], w[1] + 3, w[2]); });
        (R.pos || new Map()).forEach((p, id) => { if (!seen.has(id) && !REMOTES.has(id)) earAt(M, id, p[0], p[1] + 3, p[2]); });
      }
      function earDrop(M, id) { const a = M && M.ears.get(id); if (a) { a.remove(); M.ears.delete(id); } }
      function musicOff(fadeMs) {                     // fade out (or cut at once with 0) and take every speaker away
        if (!R || !R.mus) return; const M = R.mus; R.mus = null;
        const gone = () => M.g.remove();
        if (!fadeMs) { gone(); return; }
        for (let i = 1; i <= 8; i++) later(fadeMs * i / 8, () => { const v = String(Math.round(MUS.pct / 100 * (1 - i / 8) * 1000) / 1000); M.ears.forEach((a) => a.setAttribute("volume", v)); (M.spk || []).forEach((a) => a.setAttribute("volume", v)); if (M.v) M.v.setAttribute("volume", v); });
        later(fadeMs + 150, gone);
      }
      function musicCmd(b, c) {
        if (b === "on" && !RAID_AT.song) return "NO RAID SONG YET - IT GOES IN WHEN THE OWNER SENDS ONE";
        if (b === "on" || b === "off") { MUS.on = b === "on"; if (R && R.ph !== "folding" && R.ph !== "stopping") { if (MUS.on && !R.mus && R.ph === "fight") musicOn(); if (!MUS.on) musicOff(1500); } return "RAID MUSIC " + (MUS.on ? "ON" : "OFF"); }
        if (b === "up" || b === "down" || b === "vol") { MUS.pct = clamp(b === "vol" ? (+c || 0) : MUS.pct + (b === "up" ? 10 : -10), 0, 150);
          if (R && R.mus) { R.mus.ears.forEach((a) => a.setAttribute("volume", musVol())); (R.mus.spk || []).forEach((a) => a.setAttribute("volume", musVol())); if (R.mus.v) R.mus.v.setAttribute("volume", musVol()); } return "RAID MUSIC VOLUME " + MUS.pct + "%"; }
        if (b === "video" || b === "follow" || b === "bed") { MUS.mode = b; if (R && R.mus) musicOn(); return "RAID MUSIC MODE: " + (b === "video" ? "VIDEO (EVERYONE HEARS IT EVERYWHERE)" : "FOLLOW (A SPEAKER OVER EACH PLAYER)"); }
        return "RAID MUSIC: on / off / up / down / vol <0-150> - NOW " + (MUS.on ? "ON" : "OFF") + " AT " + MUS.pct + "%";
      }

      // ---------------------------------------------------------------- build: the castle opens into the arena
      function start(diff) {
        if (R) return R.ph === "won" || R.ph === "lost" ? "CLOSE THE ARENA FIRST (raid close)" : "THE RAID IS ALREADY " + (R.ph === "board" ? "BOARDING" : "RUNNING");
        if (diff && DIFFS[diff]) DIFF = diff;
        rules(false);
        const t = now(); LAST = null;
        R = { ph: "board", G: el("m-group", { x: RAID_AT.c[0], y: RAID_AT.c[1], z: RAID_AT.c[2] }, STAGE), P: new Map(), plats: [], lances: [], relight: [], cells: new Set(), wisps: [], lifts: [], blades: [], hidden: [],
              hp: 1, hpMax: 1, stage: 1, t0: t, boardEnd: t + BOARD_MS, paused: false, armed: false, storms: 0, n: 0, ban: null, banKind: "", nova: null, storm: null, beacon: null, lastChance: 0, ev: [], evn: 0, call: null, frz: [], hpMark: 100 };
        // what the arena replaces: the Great Hall's floor, furniture, statues, throne, harps, the helix stair, and the inside decoration
        RAID_HIDE.forEach((m) => { if (m.parentNode) { R.hidden.push([m, m.parentNode]); m.remove(); } });
        const A = R.arena = el("m-group", { sx: 0.22, sz: 0.22 }, R.G); model("icr_arena", {}, A); model("icr_mandala", { y: 0.035, sx: 36, sy: 1, sz: 36 }, A);          // round her feet, a 72 m stained-glass rose
        tween(A, "sx", 0.22, 1, 7000, "easeOutCubic"); tween(A, "sz", 0.22, 1, 7000, "easeOutCubic");
        const W = el("m-group", { sy: 0.02 }, R.G); model("icr_wall", {}, W); later(2500, () => tween(W, "sy", 0.02, 1, 6000, "easeOutCubic"));
        R.probe = el("m-position-probe", { range: 130, interval: 500, y: 10 }, R.G);
        const onProbe = (e) => { if (!R || R.ph !== "fight" || !R.armed) return; const d = e.detail || {}, id = d.connectionId; if (id === undefined || id === null || REMOTES.has(id)) return;
          const er = d.elementRelative && d.elementRelative.position; if (!er || typeof er.y !== "number") return; const q = R.P.get(id); if (!q || q.st !== "in") return;
          const y = er.y + 10, t = now();
          if (y < 1.0 && !q.surf && t - q.platAt > 1200 && t > q.grace && Math.hypot(er.x, er.z) < ARENA) { q.lowN = (q.lowN || 0) + 1; if (q.lowN >= 2) { q.lowN = 0; freeze(q, null, er.x, er.z); } } else q.lowN = 0; };
        on(R.probe, "positionenter", onProbe); on(R.probe, "positionmove", onProbe);
        // the floor: 16 pads of 29.5 m cover every inch; the wall: 32 tall pads
        for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) { const cx = -77.25 + 51.5 * i, cz = -77.25 + 51.5 * j;
          listen(PAD({ x: cx, y: -0.18, z: cz, width: 51.6, height: 0.36, depth: 51.6 }, R.G, FLOOR_MS), (k, id, P) => onFloor(k, id, P, cx, cz)); }
        // rules tablets at the rim; the banners (with her life bar) between them
        R.tabs = TAB_SPOTS.map((a) => { const [x, z] = polar(a + 22.5, 30.2), g = el("m-group", { x, z, ry: a + 22.5 + 180, sy: 0.02 }, R.G); model("icr_rules", {}, g); later(5000, () => tween(g, "sy", 0.02, 1, 1500, "easeOutBack")); return [g, a + 22.5]; });     // close by while boarding, out to the rim for the fight
        R.bars = BAN_SPOTS.map((a) => { const [x, z] = polar(a, BAN_R), g = el("m-group", { x, y: BAN_Y - 2.4, z, ry: a + 180, sx: BAN_S, sy: BAN_S, sz: BAN_S }, R.G); model("icr_hpframe", {}, g); const f = el("m-group", { x: -12.1, sx: 1 }, g); model("icr_hpfill", {}, f); return f; });
        banner("board"); R.pos = new Map(); R.posAt = new Map(); watchAll();
        call("board", "BOARDING", "The arena is opening. Tell everyone to walk out onto a platform - they lift up when the thorns come.", 2, BOARD_MS, t + BOARD_MS);
        // the Empress rises through the middle: glacier, body (swaying), halo of 16 blades (her life), two floating hands
        const B = R.boss = el("m-group", { y: -60, sx: BS, sy: BS, sz: BS }, R.G); tween(B, "y", -60, 0, 10000, "easeOutCubic");
        model("rg_base", { sx: RAID_AT.base_s, sy: RAID_AT.base_s, sz: RAID_AT.base_s }, B);
        const P = R.pose = el("m-group", { y: BODY_Y }, B);
        const sway = el("m-group", {}, P); anim(sway, "ry", -14, 14, 12000, { pingPong: true, easing: "easeInOutSine" });
        const breathe = el("m-group", {}, sway); anim(breathe, "sy", 1, 1.018, 4200, { pingPong: true, easing: "easeInOutSine" });
        model("rg_body", { sx: BODY_S, sy: BODY_S, sz: BODY_S }, breathe);
        const halo = el("m-group", { y: RAID_AT.halo[0], z: RAID_AT.halo[1] }, sway); R.halo = halo; R.spin2 = el("m-group", {}, halo); const spin = el("m-group", {}, R.spin2); anim(spin, "rz", 0, 360, 80000);
        model("icq_ring", {}, spin); model("icr_rose", { z: -0.12, sx: 4.7, sy: 4.7, sz: 4.7 }, spin);          // her halo: a stained-glass rose window
        for (let j = 0; j < 16; j++) { const a = j * 22.5 * Math.PI / 180; R.blades.push(model("icq_blade", { x: 5.0 * Math.sin(a), y: 5.0 * Math.cos(a), rz: -j * 22.5 }, spin)); }
        R.hands = [-1, 1].map((sg) => { const h = el("m-group", { x: sg * RAID_AT.hand[0], y: RAID_AT.hand[1], z: RAID_AT.hand[2] }, B), bob = el("m-group", {}, h);
          anim(bob, "y", -0.6, 0.6, 3800 + sg * 400, { pingPong: true, easing: "easeInOutSine" }); model("rg_fist", { sx: HAND_S * sg, sy: HAND_S, sz: HAND_S }, bob);
          const H = { g: h, bob, home: [sg * RAID_AT.hand[0], RAID_AT.hand[1], RAID_AT.hand[2]], on: new Map(), vuln: 0, tickAt: 0, mark: null };
          H.pad = PAD({ y: 3.9 * HAND_S / 4.6, width: 2.6 * HAND_S / 4.6, height: 0.5, depth: 6.4 * HAND_S / 4.6 }, bob, PAD_MS);          // the back of the gauntlet can be stood on (tracked like a platform)
          listen(H.pad, (k, id) => { const q = player(id); if (k === "end") { if (q.surf === H.on) q.surf = null; return; } H.on.set(id, now()); q.plat = -4; q.platAt = now(); q.surf = H.on; q.last = H.on; });
          return H; });
        // the platforms. Each owns its own patch of air (they can never touch); visual model + its pad ride in one group
        RINGS.forEach((RG, ri) => { for (let j = 0; j < RG.n; j++) {
          const a = RG.a0 + j * 360 / RG.n, [hx, hz] = polar(a, RG.r), y0 = BOARD_Y;
          const p = { i: R.plats.length, ring: ri, kind: RG.kind, hw: HW[RG.kind], a, hx, hz, ox: 0, oy: y0, oz: 0, RG, leg: null, pause: t + rand(6000, 12000), gone: false, back: 0, warn: null, safe: null, lance: null, on: new Map() };
          p.g = el("m-group", { x: hx, z: hz, ry: a }, R.G); p.gx = el("m-group", {}, p.g); p.gz = el("m-group", {}, p.gx); p.gy = el("m-group", {}, p.gz);
          p.gm = el("m-group", { y: y0 }, p.gy);                  // (as Gravity Well's islands: a group per direction, each with ONE loop made once)
          dress(p, t + 3000 + ri * 900 + j * 40); p.pause = 1e15; R.plats.push(p); } });
        // download everything that appears later now, so it is instant when it does
        const PRE = el("m-group", { y: -30, sx: 0.01, sy: 0.01, sz: 0.01 }, R.G);
        ["icr_shadow", "icr_rose", "icr_mandala", "icr_lance", "icr_spear", "icr_bolt", "icr_wisp", "icr_cell", "icr_note", "icr_perch", "icr_beacon", "icr_bpad", "icr_spikes", "icr_icicle", "icr_shock", "icr_beam", "icr_burst", "icr_pip", "icr_arrow", "icr_tide", "icr_crown1", "icr_crown2", "icr_crown3"].concat(BANNERS.map((b) => "icr_ban_" + b)).forEach((f) => model(f, {}, PRE));
        later(12000, () => PRE.remove());
        R.tk = later(250, tick);
        sfx("df_whiteout.mp3", 0.8);
        return "THE RAID IS BOARDING - THE ARENA OPENS. " + Math.round(BOARD_MS / 1000) + " s TO BOARD (OR SEND raid go)";
      }
      // a platform's model + its pad (both inside gm, so they ride together)
      function dress(p, appearAt) {
        // FRAME RATE: a platform that shattered keeps its look (tucked away far below) and gets it back when it re-forms, instead of a new model
        // each time; after 6 comebacks the look is replaced so its grow/shatter animations can't pile up
        const vis = el("m-group", { sy: 0.03 }, p.gm); p.vis = vis; model("icr_plat_" + p.kind, {}, vis);
        const grow = () => { if (vis.parentNode) tween(vis, "sy", 0.03, 1, 600, "easeOutBack"); };
        if (appearAt && appearAt > now()) later(appearAt - now(), grow); else grow();
        p.pad = PAD({ y: -0.03, width: p.hw * 1.9, height: 0.4, depth: p.hw * 1.9 }, p.gm, PAD_MS);      // (its top is 17 cm up: you stand just over the warning sigil, never on it)
        listen(p.pad, (k, id, P) => onPlat(p, k, id, P));
      }
      function rules(want) {
        if (want && !RULES && !R) { RULES = el("m-group", { x: RAID_AT.c[0], y: RAID_AT.c[1], z: RAID_AT.c[2] }, STAGE); [90, 270].forEach((a) => { const [x, z] = polar(a, 16); model("icr_rules", { x, y: 0, z, ry: a + 180 }, RULES); }); }
        else if (!want && RULES) { RULES.remove(); RULES = null; }
        return "RULES TABLETS ON THE CAVE FLOOR " + (RULES ? "UP" : "DOWN");
      }
      function cleanup(quick) {
        if (!R) return; const G = R.G, hid = R.hidden, ms = quick ? 5000 : 9000;
        cancel(R.tk); R.ph = "folding"; musicOff(quick ? 2500 : 5000); later((quick ? 2500 : 5000) + 300, () => bedHold(false));      // the castle's music comes back
        R.plats.forEach((p) => { if (p.vis && p.vis.parentNode) tween(p.vis, "sy", 1, 0.02, 700, "easeInQuad"); });
        if (R.spikes) tween(R.spikes, "sy", 1, 0.02, 1200, "easeInQuad");
        tween(R.arena, "sx", 1, 0.22, ms * 0.7, "easeInOutCubic"); tween(R.arena, "sz", 1, 0.22, ms * 0.7, "easeInOutCubic");
        later(900, () => { R && R.plats.forEach((p) => p.g.remove()); });
        later(ms + 200, () => { hid.forEach(([m, par]) => { if (!m.parentNode) par.appendChild(m); }); later(400, () => G.remove()); R = null; });
      }
      // ---------------------------------------------------------------- THE TOP 3: most lance damage (shared by everyone who charged it, plus her fist), then most rescues.
      // When the raid ends a gold, silver and bronze crown floats over their heads, with a pillar of light, and follows them until the arena folds.
      function topThree() {
        const A = []; R.P.forEach((q) => { if ((q.st === "in" || q.st === "dead") && (q.dmg > 0 || q.rescues + q.revs > 0)) A.push(q); });
        return A.sort((a, b) => b.dmg - a.dmg || (b.rescues + b.revs) - (a.rescues + a.revs)).slice(0, 3);
      }
      // Like Emberhold's markers: the crown goes where the player's own pad last felt them. On a platform it sits INSIDE that platform's moving
      // group, at the spot they stand on - so it rides along exactly while they stand still, with no guessing. On the floor it sits at the floor spot.
      // It only moves when a pad reports a new spot.
      function crownSpot(q) {
        const p = q.posSrc;
        if (p && !p.gone && q.last === p.on) return { par: p.gm, x: q.lx || 0, y: 2.7, z: q.lz || 0 };
        if (q.plat === -1 && q.posAt && typeof q.x === "number") return { par: R.G, x: q.x, y: 2.7, z: q.z };
        if (typeof q.x === "number" && (q.x || q.z)) return { par: R.G, x: q.x, y: (q.y || 0) + 2.7, z: q.z, loose: true };      // (somewhere else - a lift, a hand: their last known spot)
        return null;
      }
      function crowns(best) {
        R.crowns = [];
        best.forEach((q, i) => { const C = { q, i, par: null, g: null, x: 0, z: 0, born: true }; R.crowns.push(C); placeCrown(C); });
        if (R.crowns.length) sfx("df_win.mp3", 0.6);
        const follow = () => { if (!R || !R.crowns) return; R.crowns.forEach(placeCrown); later(300, follow); };
        later(300, follow);
      }
      function placeCrown(C) {
        const S = crownSpot(C.q); if (!S) { if (C.g && !C.g.parentNode) { C.g = null; C.par = null; } return; }
        if (S.loose && C.g && C.g.parentNode) return;                          // (already showing: wait for a real spot rather than jump to an old one)
        if (!C.g || !C.g.parentNode || C.par !== S.par) {                     // first time, or they stepped onto another platform / the floor
          if (C.g && C.g.parentNode) C.g.remove();
          C.par = S.par; C.x = S.x; C.z = S.z;
          C.g = el("m-group", { x: S.x, y: S.y, z: S.z }, S.par); const b = el("m-group", {}, C.g), sp = el("m-group", {}, b);
          anim(b, "y", 0, 0.4, 1100, { pingPong: true, easing: "easeInOutSine" }); anim(sp, "ry", 0, 360, 4000);
          const k = C.i === 0 ? 1.6 : 1.3; model("icr_crown" + (C.i + 1), { sx: k, sy: k, sz: k }, sp);
          return; }
        if (Math.hypot(S.x - C.x, S.z - C.z) > 0.15) { tween(C.g, "x", C.x, S.x, 300, "linear"); tween(C.g, "z", C.z, S.z, 300, "linear"); C.x = S.x; C.z = S.z; }
      }
      function finish(result) {
        if (!R || R.ph !== "fight") return;
        const t = now(), best = topThree(), ord = ["1st", "2nd", "3rd"];
        const podium = best.length ? " TOP 3 (crowns over their heads): " + best.map((q, i) => ord[i] + " #" + q.id + " (" + Math.round(q.dmg * 10) / 10 + " lances, " + (q.rescues + q.revs) + " freed)").join(" - ") : "";
        call(result, result === "won" ? "VICTORY!" : "THE ROOTS WIN", (result === "won" ? "The Root Guardian has fallen after " + clock(t - (R.fightAt || t)) + "!" : "Every raider is tangled after " + clock(t - (R.fightAt || t)) + ".") + podium + " The arena closes by itself in 45 s - or press CLOSE THE ARENA sooner.", 5, 35000, t + 45000);
        LAST = Object.assign(snapshot(), { crowns: best.map((q) => q.id), ph: result, took: Math.round((t - (R.fightAt || t)) / 1000) }); R.ph = result;
        clearWisps(); if (R.beacon) { R.beacon.g.remove(); R.beacon = null; }
        R.P.forEach((q) => { if (q.st === "dead") thaw(q, null, true); });
        if (result === "won") {
          pose("rx", -22, 1800, "easeOutCubic"); R.hands.forEach((h, i) => { tween(h.g, "y", +h.g.getAttribute("y"), -2, 1700, "easeInQuad"); later(1700, () => { if (R) burst([+h.g.getAttribute("x") * BS, 0.3, +h.g.getAttribute("z") * BS], 2.5, i === 0); }); });
          for (let i = 0; i < 9; i++) later(300 + i * 230, () => { if (R) burst([rand(-5, 5) * BK, rand(14, 34) * BK, rand(-3, 5) * BK], rand(2, 3.5) * BK, i % 3 === 0); });
          later(1900, () => { if (!R) return; tween(R.boss, "y", 0, -30 * BK, 3800, "easeInCubic"); tween(R.halo, "sx", 1, 1.8, 700, "easeOutQuad"); tween(R.halo, "sy", 1, 1.8, 700, "easeOutQuad"); later(700, () => { if (R && R.halo.parentNode) { burst([0, 34 * BK, 0], 5 * BK, true); R.halo.remove(); } }); });
          sfx("df_shatter.mp3"); later(900, () => sfx("df_win.mp3")); }
        if (R.spikes) tween(R.spikes, "sy", 1, 0.02, 1500, "easeInQuad");
        R.armed = false; banner(result === "won" ? "win" : "lost");
        hostMsg(result === "won" ? "RAID WON - THE ROOT GUARDIAN IS TORN OUT BY THE ROOTS" : "RAID LOST - THE GUARDIAN HAS TANGLED EVERYONE");
        crowns(best);
        // the arena stays open for 35 s (or until the host presses CLOSE THE ARENA), then everyone gets 10 s to walk to the middle before it folds
        later(35000, () => { if (R && R.ph === result) cmd(["raid", "close"]); });
      }

      // ---------------------------------------------------------------- the banners (four round the rim, each with her life bar)
      function banner(kind, ms) {
        if (!R) return; const t = now();
        if (R.banKind && R.banKind !== kind && t < (R.banUntil || 0) && (BAN_PRI[kind] || 0) < (BAN_PRI[R.banKind] || 0)) return;
        const cen = R.ph !== "board";                    // (while boarding the rules tablets stand where the inner banners go)
        // the banners are built once (each pops up the first time); after that a new message only swaps the picture on them - one small change per
        // banner instead of rebuilding all eight (every attack switches them, so this matters with 90 players)
        const mk = (a, r, y, ry, s) => { const [x, z] = polar(a, r); const g = el("m-group", { x, y, z, ry, sx: s, sz: s }, R.G), m = model("icr_ban_" + kind, {}, g); tween(g, "sy", 0.05, s, 400, "easeOutBack"); return m; };
        if (!R.ban) R.ban = BAN_SPOTS.map((a) => mk(a, BAN_R, BAN_Y, a + 180, BAN_S));
        if (cen && R.ban.length < 8) R.ban = R.ban.concat(CEN_SPOTS.map((a) => mk(a, CEN_R, CEN_Y, a, CEN_S)));
        if (R.banKind !== kind) { const src = url("icr_ban_" + kind); R.ban.forEach((m) => { if (m.getAttribute("src") !== src) m.setAttribute("src", src); }); }
        R.banKind = kind; R.banUntil = ms ? t + ms : 0;
        cancel(R.banT); if (ms) R.banT = later(ms, () => { if (R && R.banKind === kind) { R.banUntil = 0; banner(R.ph === "fight" ? "fight" : R.ph === "board" ? "board" : kind); } });
      }
      // ---------------------------------------------------------------- CALLOUTS for the host's remote: what just happened, and what to tell the players.
      // Every event goes in the feed; the big headline only gives way to something as important or more (a lance hit never hides a FROST WAVE countdown).
      function call(k, head, say, pri, ms, at) {
        if (!R) return; const t = now(), L = R.ev[R.ev.length - 1];
        if (L && L.k === k && L.h === head && t - L.t < 1500) { if (R.call && R.call.k === k) R.call.until = Math.max(R.call.until, t + (ms || 6000)); return; }      // (both fists at once: one callout)
        R.evn = (R.evn || 0) + 1;
        R.ev.push({ n: R.evn, t, s: Math.max(0, Math.round((t - (R.fightAt || R.t0)) / 1000)), k, h: head, m: say, p: pri }); if (R.ev.length > 40) R.ev.shift();
        if (!R.call || t >= R.call.until || pri >= R.call.p) R.call = { n: R.evn, k, h: head, m: say, p: pri, until: t + (ms || 6000), at: at || 0 };
      }
      const clock = (ms) => { const s = Math.max(0, Math.round(ms / 1000)); return Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0"); };
      const ids = (A) => A.slice(0, 6).map((q) => "#" + q.id).join(" ") + (A.length > 6 ? " +" + (A.length - 6) : "");
      function lifeBar() {                             // (at most once a second: her fist takes a bite every half second, and there are 8 bars)
        const t = now(); if (R.barT && t - R.barT < 1000) { if (!R.barQ) R.barQ = later(1000 - (t - R.barT), () => { if (R) { R.barQ = 0; lifeBar(); } }); return; }
        R.barT = t; const f = clamp(R.hp / R.hpMax, 0.002, 1); R.bars.forEach((b) => { const was = +b.getAttribute("sx"); if (Math.abs(was - f) > 0.001) tween(b, "sx", was, f, 600, "easeOutCubic"); }); }

      // ---------------------------------------------------------------- freezing, ice cells, rescues
      function freeze(q, p, x, z) {
        if (q.st !== "in") return; q.st = "dead"; q.deaths++; q.plat = -1; q.last = null; q.surf = null; cellAt(q, p, x, z); R.frz.push(q);
        const t = now(); if (t - (R.lastFreeze || 0) > 1200) { R.lastFreeze = t; sfx("df_freeze.mp3", 0.7); }
      }
      // the cell: on a platform (rides with it) or on the floor. Walls + roof are pads; the roof is gold: stand on it to free them
      function freezeAt(q, x, y, z) { if (q.st !== "in") return; q.st = "dead"; q.deaths++; q.plat = -1; q.last = null; q.surf = null; cellAt(q, null, x, z, y); R.frz.push(q); const t = now(); if (t - (R.lastFreeze || 0) > 1200) { R.lastFreeze = t; sfx("df_freeze.mp3", 0.7); } }
      function cellAt(q, p, x, z, y) {
        if (q.cell) dropCell(q);
        const par = p ? p.gm : R.G, c = { q, p, x, z, y: y || 0, thaw: 0, roof: new Map() };
        c.g = el("m-group", { x, y: p ? 0.06 : (y || 0), z }, par);
        if (!p && y > 0.5) PAD({ y: -0.12, width: 4.6, height: 0.3, depth: 4.6 }, c.g);          // in mid-air the cell has its own floor
        const v = el("m-group", { sy: 0.05 }, c.g); model("icr_cell", {}, v); tween(v, "sy", 0.05, 1, 450, "easeOutCubic");
        model("icr_note", { "visible-to": String(q.id) }, c.g);
        [[2.2, 0, 0.3, 4.4], [-2.2, 0, 0.3, 4.4], [0, 2.2, 4.4, 0.3], [0, -2.2, 4.4, 0.3]].forEach(([wx, wz, w, d]) => PAD({ x: wx, y: 2.05, z: wz, width: w, height: 4.1, depth: d }, c.g));
        c.roofPad = PAD({ y: 4.25, width: 4.7, height: 0.3, depth: 4.7 }, c.g, PAD_MS);
        listen(c.roofPad, (k, id) => { const r = player(id); if (k === "end") { if (r.surf === c.roof) r.surf = null; } else if (r.st === "in") { c.roof.set(id, now()); r.plat = -2; r.platAt = now(); r.surf = c.roof; r.last = c.roof; } });
        q.cell = c; R.cells.add(c); if (p) p.cells = (p.cells || new Set()).add(c);
      }
      function dropCell(q) { const c = q.cell; if (!c) return; c.g.remove(); R.cells.delete(c); if (c.p && c.p.cells) c.p.cells.delete(c); q.cell = null; }
      function thaw(q, by, quiet) {
        if (q.st !== "dead") return; const c = q.cell, t = now(); q.st = "in"; q.grace = t + (c && c.p ? 3000 : GRACE_MS);      // (freed inside a cell on a platform: they never "land", so 3 s to get their bearings)
        let safe = 6000;
        if (c && !c.p && !quiet) { safe = lift(c.x, c.z, c.y) + 7000; q.grace = t + safe; }   // on the floor or in mid-air: an ice lift catches them (and their rescuers) right where
        dropCell(q);                                                                          // they stand and carries them up to the side of the nearest platform
        (by || []).forEach((r) => { r.rescues++; r.grace = Math.max(r.grace, t + safe); });
        if (by && by.length) call("rescue", "RESCUE", ids(by) + " freed #" + q.id + " - shout them out!", 1, 4000);
        if (!quiet) sfx("df_crack.mp3", 0.6);
      }
      function lift(x, z, y0) {                       // returns how long the ride takes
        y0 = (y0 || 0) - 0.35; const t = now(); let best = null, bd = 1e9;           // (starts just under their feet and rises into them, like a platform lifting its riders)
        R.plats.forEach((p) => { if (p.gone || (p.hold && p.hold > t)) return; const c = ppos(p, t), d = Math.hypot(c[0] - x, c[2] - z); if (d < bd) { bd = d; best = p; } });     // (one lift per platform)
        let tx = x, ty = Math.max(y0, 10.5), tz = z;
        if (best) { const tEnd = best.leg ? Math.max(t, best.leg.t0 + best.leg.dur) : t; best.hold = tEnd + 14000; best.pause = Math.max(best.pause, best.hold);     // it holds still (after its current move) while the lift docks
          const c = ppos(best, tEnd + 1); let ux = x - c[0], uz = z - c[2], d = Math.hypot(ux, uz);
          if (d < 0.5) { const rr = Math.hypot(c[0], c[2]) || 1; ux = c[0] / rr; uz = c[2] / rr; } else { ux /= d; uz /= d; }       // (right under it: go out the far side)
          tx = c[0] + ux * (best.hw + 3.2); tz = c[2] + uz * (best.hw + 3.2); ty = c[1] + 0.5; }       // always beside it, a step above its top - never rising up through it
        const dur = clamp(Math.hypot(tx - x, ty - y0, tz - z) / 3.2 * 1000, 2500, 8000);
        const g = el("m-group", { x: r3(x), y: r3(y0), z: r3(z), sx: 1.8, sy: 1.8, sz: 1.8 }, R.G); model("icr_perch", {}, g); g._dock = best;
        const pad = PAD({ y: -0.11 / 1.8, width: 2.75, height: 0.17, depth: 2.75 }, g, PAD_MS);               // 4.95 m square: catches the rescuers on the roof too
        listen(pad, (k, id) => { if (k !== "end") { const q = player(id); q.plat = -3; q.platAt = now(); q.surf = null; q.last = null; } });
        later(400, () => { if (!g.parentNode) return; glide(g, "y", y0, ty, dur, "easeInOutSine"); glide(g, "x", x, tx, dur, "easeInOutSine"); glide(g, "z", z, tz, dur, "easeInOutSine"); });
        later(400 + dur + 9000, () => { tween(g, "sx", 1.8, 0.02, 900, "easeInQuad"); tween(g, "sz", 1.8, 0.02, 900, "easeInQuad"); later(950, () => g.remove()); });
        return 400 + dur;
      }
      function reviveAll(by) {
        const t = now(); let n = 0;
        R.P.forEach((q) => { if (q.st === "dead") { thaw(q, null, false); n++; } });
        if (R.beacon) { R.beacon.g.remove(); R.beacon = null; } R.nextBeacon = t + D().beacon * 1000; R.lastChance = t;
        if (by) by.revs += n;
        if (n) { banner("revived", 6000); sfx("df_go.mp3"); }
        if (by) hostMsg("FREED " + n + " - PLAYER #" + by.id + " REACHED THE BEACON");
        if (n) call("revived", "EVERYONE IS FREE", (by ? "#" + by.id + " reached the beacon and freed " : "Freed ") + n + " - root lifts carry them back up.", 3, 6000);
        return n ? "FREED " + n : "NOBODY IS TANGLED";
      }
      function lightBeacon(last) {
        if (R.beacon) return "THE BEACON IS ALREADY LIT";
        const g = el("m-group", { x: BEACON[0], y: BEACON[1], z: BEACON[2] }, R.G), sp = el("m-group", { y: 2.6 }, g);
        model("icr_bpad", {}, g); anim(sp, "rz", 0, 360, 6000); model("icr_beacon", { sx: 1.4, sy: 1.4, sz: 1.4 }, sp); tween(g, "sy", 0.05, 1, 600, "easeOutBack");
        const pad = PAD({ y: -0.14, width: 4.4, height: 0.4, depth: 4.4 }, g, PAD_MS);
        listen(pad, (k, id) => { if (k === "end") return; const q = player(id); if (q.st === "in" && R.ph === "fight") reviveAll(q); });
        R.beacon = { g, until: now() + (last ? 22000 : 18000) }; banner(last ? "last" : "beacon", 7000); sfx("df_pop.mp3");
        call(last ? "last" : "beacon", last ? "LAST CHANCE - BEACON LIT" : "THE BEACON IS LIT", "A gold step glows in front of its face for " + (last ? 22 : 18) + " s - whoever lands on it frees EVERY tangled player.", last ? 3 : 2, 7000, R.beacon.until);
        return "THE BEACON IS LIT";
      }

      // ---------------------------------------------------------------- platforms: wandering, shattering, coming back
      function nextLeg(p, t) {
        const RG = p.RG, sp = D().speed * stageMul(), r = R0(); let k, to, v;
        if (r < 0.56) { k = "oy"; to = rand(RG.ylo, RG.yhi); if (Math.abs(to - p.oy) < 2) to = p.oy > (RG.ylo + RG.yhi) / 2 ? RG.ylo + R0() * 1.5 : RG.yhi - R0() * 1.5; v = rand(1.3, 2.3); }
        else if (r < 0.78) { k = "ox"; to = rand(-RG.wt, RG.wt); v = rand(0.7, 1.3); }
        else { k = "oz"; to = rand(-RG.wr, RG.wr); v = rand(0.7, 1.3); }
        if (Math.abs(to - p[k]) < 0.5) { p.pause = t + 800; return; }
        const dur = Math.abs(to - p[k]) / (v * sp) * 1000;
        p.leg = { k, from: p[k], to, t0: t, dur }; glide(p.gm, ATTR[k], p[k], to, dur, "easeInOutSine"); p.nAnim = (p.nAnim || 0) + 1;
      }
      // FRAME RATE (Ride Lab 3's cure): every stretch a platform moves is a new animation on its group, and they keep costing frames until that group
      // is deleted. So between stretches, once a platform has made 10 and NOBODY is on it, it gets a fresh group: everything on it moves over, the old
      // group (and every animation on it) is deleted. Same smooth wandering as always - the animations just don't pile up.
      function freshPlat(p, t) {
        if ((p.nAnim || 0) < 10 || p.gone || p.on.size || p.warn || (p.cells && p.cells.size) || p.leg) return;
        for (const q of R.P.values()) if (q.plat === p.i || q.last === p.on || (q.cell && q.cell.p === p)) return;
        const old = p.gm, g = el("m-group", { x: r3(p.ox), y: r3(p.oy), z: r3(p.oz) }, p.g);
        Array.from(old.children).forEach((c) => { if (c.tagName !== "M-ATTR-ANIM") g.appendChild(c); });
        if (old._gl) Object.values(old._gl).forEach((rec) => rec && cancel(rec.h));
        old.remove(); p.gm = g; p.nAnim = 0; p.fresh = (p.fresh || 0) + 1;
      }
      // FRAME RATE: a platform's drifting is set up ONCE - an up/down drift and a sideways and an in/out sway that repeat by themselves, with short
      // pauses at the ends - so no new animation is ever added to it again. (It used to get a new animation for every stretch it moved: about 2,300 a
      // minute across the arena, and every one of them kept costing frames until the end of the raid - the frame rate sank the longer it went on.)
      function startLoop(p, t) {
        const RG = p.RG, sp = D().speed, t0 = Math.round(now()), mot = {};
        // (plain ping-pong loops with NO pause at the ends - exactly Gravity Well's bob; a ping-pong-delay is the one thing its islands don't use,
        // and the platforms didn't move as smoothly with it. The easing still slows them gently into every turn.)
        const axis = (k, g, attr, a, b, v) => { if (Math.abs(b - a) < 0.6) b = a + (b >= a ? 0.6 : -0.6); const one = Math.abs(b - a) / (v * sp) * 1000;
          mot[k] = { a, b, D: Math.round(one * 2), dl: 0, t0 };
          el("m-attr-anim", { attr, start: r3(a), end: r3(b), duration: mot[k].D, loop: "true", "ping-pong": "true", easing: "easeInOutSine", "start-time": t0 }, g); };
        let yb = rand(RG.ylo, RG.yhi); if (Math.abs(yb - p.oy) < 2.5) yb = p.oy > (RG.ylo + RG.yhi) / 2 ? RG.ylo + R0() * 1.5 : RG.yhi - R0() * 1.5;
        axis("oy", p.gy, "y", 0, yb - p.oy, rand(0.8, 1.4));           // up and down, from where it rose to
        axis("ox", p.gx, "x", 0, rand(-RG.wt, RG.wt), rand(0.35, 0.6));   // sideways
        axis("oz", p.gz, "z", 0, rand(-RG.wr, RG.wr), rand(0.35, 0.6));   // in and out
        p.mot = mot; p.leg = null;
      }
      function rise(t) {
        R.risen = true;
        R.plats.forEach((p, i) => { unmark(p, "safe"); if (p.gone) return; const to = rand(p.RG.up[0], p.RG.up[1]), dur = Math.max(1200, (to - p.oy) / RISE_V * 1000), t0 = t + 400 + (i % 6) * 120;
          later(t0 - t, () => { if (!R || p.gone) return; p.leg = { k: "oy", from: p.oy, to, t0: now(), dur }; glide(p.gm, "y", p.oy, to, dur, "easeInOutSine"); p.nAnim = (p.nAnim || 0) + 1; });
          p.pause = R.boardEnd + rand(300, 2500); });
      }
      function mark(p, at, kind) {                  // "warn": this platform is about to be hit (invisible - her attack itself is the warning)
        if (p.gone || p[kind]) return; p[kind] = { m: null, at };                    // no coloured tile: the warning is her fist / the icicle above it...
        if (kind !== "warn") return;                                                 // ...and its SHADOW: a dark patch with a glowing rim grows on the platform until the blow lands
        const ms = Math.max(400, at - now()), g = el("m-group", { y: 0.12, sx: p.hw * 0.3, sy: 1, sz: p.hw * 0.3 }, p.gm), sp = el("m-group", {}, g);
        anim(sp, "ry", 0, 360, 2400); model("icr_shadow", {}, sp);      // the spinning frost sigil, as before - now just UNDER the platform's pad, so it can't turn or drag anyone standing on it                               // a frost sigil that spins and spreads until the blow lands
        tween(g, "sx", p.hw * 0.3, p.hw * 0.74, ms, "easeInQuad"); tween(g, "sz", p.hw * 0.3, p.hw * 0.74, ms, "easeInQuad"); p[kind].m = g;
        later(ms + 4000, () => { if (g.parentNode) g.remove(); });
      }
      function unmark(p, kind) { if (p[kind]) { if (p[kind].m) p[kind].m.remove(); p[kind] = null; } }
      function shatter(p, backMs, hit) {
        if (p.gone) return;
        if (hit && R.ph === "fight") { const t = now(), c = ppos(p, t);           // whoever is still on it when her blow lands is frozen right there, in mid-air
          p.on.forEach((at, id) => { const q = R.P.get(id); if (q && q.st === "in" && q.surf === p.on && t > q.grace) { const lx = q.plat === p.i ? q.lx : 0, lz = q.plat === p.i ? q.lz : 0, w = ppos(p, t, lx, lz); freezeAt(q, w[0], w[1] + 0.06, w[2]); } }); } p.gone = true; p.back = now() + (backMs || D().regen * 1000); unmark(p, "warn"); unmark(p, "safe");
        if (p.lance) unLance(p, true);
        if (p.cells) { p.cells.forEach((c) => { R.cells.delete(c); c.g.remove(); c.q.cell = null; }); p.cells.clear(); }          // the frozen fall with it; their cell re-forms where they land
        const v = p.vis; tween(v, "sy", 1, 0.02, 380, "easeInQuad"); later(420, () => v.remove()); p.pad.remove(); p.pad = null; p.vis = null; p.on.clear();
        R.P.forEach((q) => { if (q.plat === p.i) q.plat = -1; });
      }
      function regen(p) { p.gone = false; dress(p, 0); p.pause = now() + 1200; }

      // ---------------------------------------------------------------- lances: stand on gold to charge; full = it strikes her
      function lightLance() {
        const t = now(), lit = R.lances.map((p) => ppos(p, t));
        const C = shuffle(R.plats.filter((p) => !p.gone && !p.warn && !p.lance && !p.safe));
        const p = C.find((p) => lit.every((w) => Math.hypot(w[0] - p.hx, w[2] - p.hz) > 16)) || C[0]; if (!p) return false;
        const g = el("m-group", { y: 0.02 }, p.gm), pl = el("m-group", { sx: p.hw, sz: p.hw }, g); model("icr_lance", {}, pl);
        const sp = el("m-group", { y: 0.1, sx: 0.35, sy: 0.35, sz: 0.35 }, g), spn = el("m-group", {}, sp); anim(spn, "ry", 0, 360, 9000); model("icr_spear", {}, spn);      // the Celestial Lance: a small glint that grows to full size as it charges, slowly turning
        const ar = el("m-group", { y: 7.5 }, g), arb = el("m-group", {}, ar); anim(arb, "y", 0, 1.6, 900, { pingPong: true, easing: "easeInOutSine" });     // a big gold arrow bobbing over it: GATHER HERE
        const ars = el("m-group", { sx: 1.6, sy: 1.6, sz: 1.6 }, arb); anim(ars, "ry", 0, 360, 6000); model("icr_arrow", {}, ars);
        const pips = []; for (let j = 0; j < 6; j++) { const [x, z] = polar(j * 60 + 30, 1.5), pg = el("m-group", { x, y: 0.1, z, sy: 0.05 }, g); model("icr_pip", {}, pg); pips.push(pg); }
        p.lance = { g, sp, pips, lit: 0, charge: 0, shown: 0.35, by: new Map() }; R.lances.push(p); return true;
      }
      function unLance(p, broken) { if (!p.lance) return; p.lance.g.remove(); p.lance = null; R.lances = R.lances.filter((x) => x !== p); R.relight.push(now() + (broken ? RELIGHT_MS + 1500 : RELIGHT_MS)); }
      function fire(p) {
        const t = now(), L = p.lance, w = ppos(p, t), H = [HEART[0] * BS, HEART[1] * BS, HEART[2] * BS], from = [w[0], w[1] + 2.5, w[2]];
        const dx = H[0] - from[0], dy = H[1] - from[1], dz = H[2] - from[2], hz = Math.hypot(dx, dz);
        const b = el("m-group", { x: from[0], y: from[1], z: from[2], ry: Math.atan2(dx, dz) * 180 / Math.PI, rx: -Math.atan2(dy, hz) * 180 / Math.PI }, R.G); model("icr_bolt", {}, b);
        ["x", "y", "z"].forEach((ax, j) => tween(b, ax, from[j], H[j], 650, "easeInQuad")); later(700, () => { b.remove(); sfx("df_shatter.mp3", 0.55); });
        const k = L.by.size || 1; L.by.forEach((_, id) => { const q = R.P.get(id); if (q) q.dmg += 1 / k; });
        unLance(p, false); later(650, () => { if (R && R.ph === "fight") hurt(1); });
        { const by = []; L.by.forEach((_, id) => { const q = R.P.get(id); if (q) by.push(q); }); const left = Math.max(0, Math.round(100 * (R.hp - 1) / R.hpMax));
          call("hit", "GOLD LANCE HIT", (by.length ? ids(by) + " fired a gold lance" : "A gold lance struck her") + " - its life " + left + "%.", 1, 5000); }
      }
      function hurt(n) {
        R.hp = Math.max(0, R.hp - n); lifeBar();
        if (R.ph === "fight") { const f = rand(-1, 1) < 0 ? -1 : 1; pose("rx", -6, 140, "easeOutQuad"); pose("rz", f * 4, 140, "easeOutQuad"); later(160, () => { if (R) { pose("rx", 0, 900, "easeOutBack"); pose("rz", 0, 900, "easeOutBack"); } }); burst([HEART[0] * BS, HEART[1] * BS, HEART[2] * BS + 2], 2.2, false); }
        const keep = Math.ceil(16 * R.hp / R.hpMax); while (R.blades.length > keep) { const b = R.blades.pop(); if (b.parentNode) b.remove();
          const x0 = rand(-5, 5) * BS, y0 = (BODY_Y + RAID_AT.halo[0] + rand(2, 5)) * BS, g = el("m-group", { x: x0, y: y0, z: -2.6 * BS, rz: rand(0, 360), sx: BS, sy: BS, sz: BS }, R.G), sp = el("m-group", {}, g);
          model("icq_blade", {}, sp); anim(sp, "rx", 0, 360, 700); tween(g, "y", y0, 0.3, 1600, "easeInQuad"); tween(g, "x", x0, x0 * 1.6, 1600, "linear"); later(1650, () => { g.remove(); if (R) burst([x0 * 1.6, 0.3, -2.6 * BS], 1.2, false); }); }
        { const pc = 100 * R.hp / R.hpMax, m = [75, 50, 25, 10].find((v) => pc <= v && R.hpMark > v); if (m && R.hp > 0) { R.hpMark = m; call("hp", "ITS LIFE " + m + "%", m <= 10 ? "She is almost done - everyone on the gold!" : m <= 25 ? "A quarter left - keep the lances charging!" : "Keep it up!", 1, 4000); } }
        const st = R.hp <= R.hpMax / 3 ? 3 : R.hp <= R.hpMax * 2 / 3 ? 2 : 1;
        if (st > R.stage) { R.stage = st; banner("rage", 5000); call("rage", "STAGE " + st + " - SHE IS ENRAGED", "Faster platforms and more attacks from here on" + (st === 3 ? " - last third of its life!" : "."), 3, 6000); sfx("df_whiteout.mp3"); [0, 1, 2, 3, 4, 5].forEach((i) => later(i * 160, () => { if (R) pose("rz", i === 5 ? 0 : (i % 2 ? -5 : 5), 150); })); later(100, () => { if (R) { tween(R.halo, "sx", 1, 1.35, 300, "easeOutBack"); tween(R.halo, "sy", 1, 1.35, 300, "easeOutBack"); later(600, () => { if (R) { tween(R.halo, "sx", 1.35, 1, 900); tween(R.halo, "sy", 1.35, 1, 900); } }); } }); if (R.storms > 0) { R.storms--; R.nextAtk = now() + 6000; later(5500, () => { if (R && R.ph === "fight") storm(); }); } }
        if (R.hp <= 0) finish("won");
      }

      // ---------------------------------------------------------------- her attacks
      // ---------------------------------------------------------------- HER MOVES. Every blow is shown before it lands: the fist hangs over
      // your platform, the icicle hangs above it, the beam charges in her palm - get off before it comes down.
      const Lf = (ms, f) => later(Math.max(0, ms), () => { if (R && R.ph === "fight") f(); });
      const W2B = (c) => [c[0] / BS, c[1] / BS, c[2] / BS];
      function handTo(h, c, ms, ease) { const b = W2B(c); ms = Math.max(60, ms); ["x", "y", "z"].forEach((ax, j) => tween(h.g, ax, +h.g.getAttribute(ax), b[j], ms, ease || "easeInOutSine")); h.n = (h.n || 0) + 3; h.busy = Math.max(h.busy || 0, now() + ms); }
      function handHome(h, ms) { ms = ms || 1500; ["x", "y", "z"].forEach((ax, j) => tween(h.g, ax, +h.g.getAttribute(ax), h.home[j], ms, "easeInOutSine")); h.n = (h.n || 0) + 3; h.busy = Math.max(h.busy || 0, now() + ms); }
      // FRAME RATE: every move of her hand is a new animation on the hand's group, and they keep costing frames until that group is deleted (your Ride
      // Lab tests). So once a hand has made ~15 moves and is resting at home, it gets a fresh group: the hand moves over into it, the old group goes.
      function freshHand(h) {
        const t = now(); if ((h.n || 0) < 45 || t < (h.busy || 0) + 1500 || h.vuln > t || h.on.size) return;
        const g = el("m-group", { x: h.g.getAttribute("x"), y: h.g.getAttribute("y"), z: h.g.getAttribute("z") }, h.g.parentNode);
        g.appendChild(h.bob); h.g.remove(); h.g = g; h.n = 0;
      }
      const handW = (h) => [+h.g.getAttribute("x") * BS, +h.g.getAttribute("y") * BS, +h.g.getAttribute("z") * BS];
      function pose(attr, to, ms, ease) { tween(R.pose, attr, +(R.pose.getAttribute(attr) || (attr === "y" ? BODY_Y : 0)), to, ms, ease || "easeInOutSine"); }
      // FRAME RATE: a pool of 12 ice bursts, reused (moved to the spot, popped, tucked away far below) instead of one made and deleted per blow;
      // each is replaced after 10 uses so its pop animations can't pile up
      function burst(c, s, sound) {
        R.bursts = R.bursts || []; const t = now();
        let B = R.bursts.find((b) => t >= b.free && b.g && b.g.parentNode);
        if (!B && R.bursts.length < 12) { B = { g: null, uses: 99, free: 0 }; R.bursts.push(B); }
        if (!B) B = R.bursts.reduce((a, b) => (a.free < b.free ? a : b));
        if (B.uses >= 10 || !B.g || !B.g.parentNode) { if (B.g && B.g.parentNode) B.g.remove(); B.g = el("m-group", { y: -400, sx: 0.2, sy: 0.2, sz: 0.2 }, R.G); model("icr_burst", {}, B.g); B.uses = 0; }
        const g = B.g; B.uses++; B.free = t + 800; const at = [c[0], c[1] + 0.3, c[2], rand(0, 360)]; ["x", "y", "z", "ry"].forEach((k, i) => g.setAttribute(k, String(r3(at[i]))));
        tween(g, "sx", 0.2, s, 380, "easeOutCubic"); tween(g, "sy", 0.2, s, 380, "easeOutCubic"); tween(g, "sz", 0.2, s, 380, "easeOutCubic");
        later(420, () => { tween(g, "sy", s, 0.02, 300, "easeInQuad"); later(320, () => { if (B.g === g && t + 800 >= B.free - 1) g.setAttribute("y", "-400"); }); }); if (sound) sfx("df_shatter.mp3", 0.5);
      }
      function shock(c, r0, r1, ms, sy) {
        const g = el("m-group", { x: c[0], y: c[1] + 0.15, z: c[2], sy: sy || 1 }, R.G); model("icr_shock", {}, g);
        tween(g, "sx", r0, r1, ms, "easeOutQuad"); tween(g, "sz", r0, r1, ms, "easeOutQuad"); later(ms, () => g.remove());
      }
      function slam(h, p, t, W) {                    // the fist rises over the platform, follows it, then smashes down at the moment it shatters
        const c = ppos(p, t + W); handTo(h, [c[0], c[1] + 10.5 * HK, c[2]], W * 0.5);
        const glow = el("m-group", { y: 2.3, sx: 0.1, sy: 0.1, sz: 0.1 }, h.bob), gs = el("m-group", {}, glow); anim(gs, "ry", 0, 360, 900); model("icr_wisp", {}, gs);   // frost gathering round the fist
        ["sx", "sy", "sz"].forEach((a) => tween(glow, a, 0.1, 2.6, W - 300, "easeInQuad")); Lf(W - 250, () => glow.remove()); later(W + 200, () => { if (glow.parentNode) glow.remove(); });
        Lf(W * 0.35, () => sfx("df_crack.mp3", 0.35));
        Lf(W * 0.55, () => { const c2 = ppos(p, t + W); handTo(h, [c2[0], c2[1] + 9.7 * HK, c2[2]], W * 0.45 - 330); });
        Lf(W - 300, () => { const c3 = ppos(p, t + W); handTo(h, [c3[0], c3[1] + 2.4 * HK, c3[2]], 300, "easeInCubic");
          Lf(300, () => { burst(c3, 1.8, true); shock(c3, 1, 7, 600);
            handTo(h, [c3[0], c3[1] - FIST_REST, c3[2]], 500, "easeOutQuad");                 // the fist sinks a little and rests there, its back level with the platforms round it
            banner("fist", VULN_MS); call("fist", "HER FIST IS DOWN", "Jump on her fist NOW - every second someone stands on it hurts her.", 2, VULN_MS, now() + VULN_MS);
            const tok = h.vuln = now() + VULN_MS; if (h.mark) h.mark.remove(); h.mark = el("m-group", { y: 4.2, sx: 1.4, sz: 3.1 }, h.bob); model("icr_lance", {}, h.mark); tween(h.mark, "sy", 0.05, 1, 300, "easeOutBack");
            Lf(VULN_MS, () => { if (h.vuln !== tok) return; h.vuln = 0; if (h.mark) { h.mark.remove(); h.mark = null; } handHome(h, 1500); }); }); });     // (only its own window - a newer slam may have reopened it)
      }
      function icicle(p, t, W) {                     // a GREAT ICICLE tears out of the sky 30 m over the platform, trembles with a beam of frost locked on it, then
        const c = ppos(p, t + W), top = c[1] + 30, L = 12;      // smashes down (half a second) trailing frost - and the platform shatters a moment later
        const g = el("m-group", { x: r3(c[0]), y: r3(top), z: r3(c[2]), sx: 0.05, sy: 0.05, sz: 0.05 }, R.G), sh = el("m-group", {}, g);
        model("icr_icicle", {}, sh); ["sx", "sy", "sz"].forEach((a) => tween(g, a, 0.05, 1, Math.min(900, W * 0.35), "easeOutBack"));
        burst([c[0], top - 0.3, c[2]], 2.4, false); anim(sh, "rz", -2.2, 2.2, 110, { pingPong: true });
        const ln = el("m-group", { x: r3(c[0]), y: r3(top - L), z: r3(c[2]), rx: 90 }, R.G), lm = el("m-group", { sz: r3(Math.max(1, top - L - c[1])), sx: 0.1, sy: 0.1 }, ln);       // the target line
        model("icr_beam", {}, lm); later(Math.min(900, W * 0.35), () => { if (lm.parentNode) anim(lm, "sx", 0.12, 0.32, 260, { pingPong: true, easing: "easeInOutSine" }); });
        const FALL = 450;
        Lf(W - 200 - FALL, () => { ln.remove(); const c2 = ppos(p, t + W); g.setAttribute("x", r3(c2[0])); g.setAttribute("z", r3(c2[2])); tween(g, "y", top, c2[1] + L, FALL, "easeInQuad");
          const tr = el("m-group", { rx: -90 }, g), tm = el("m-group", { sz: 0.1, sx: 1.6, sy: 1.6 }, tr); model("icr_beam", {}, tm); tween(tm, "sz", 0.1, 16, FALL, "easeInQuad");   // its frost trail
          Lf(FALL, () => { g.remove(); burst([c2[0], c2[1] + 0.4, c2[2]], 2.6, true); shock(c2, 1, 10, 700, 1.6); }); });
        later(W + 1500, () => { if (g.parentNode) g.remove(); if (ln.parentNode) ln.remove(); });
      }
      function beam(h, p, t, W) {                    // she points; the frost charges in her palm, then a beam cracks across to the platform
        const c = ppos(p, t + W), mid = [c[0] * 0.55, c[1] + 6, c[2] * 0.55]; handTo(h, mid, W * 0.6);
        const glow = el("m-group", { sx: 0.05, sy: 0.05, sz: 0.05 }, h.g.firstChild); model("icr_wisp", {}, glow);
        tween(glow, "sx", 0.05, 0.45, W * 0.9, "easeInQuad"); tween(glow, "sy", 0.05, 0.45, W * 0.9, "easeInQuad"); tween(glow, "sz", 0.05, 0.45, W * 0.9, "easeInQuad");
        Lf(W - 140, () => { glow.remove(); const a = handW(h), c2 = ppos(p, t + W), dx = c2[0] - a[0], dy = c2[1] + 0.8 - a[1], dz = c2[2] - a[2], L = Math.hypot(dx, dy, dz);
          const g = el("m-group", { x: a[0], y: a[1], z: a[2], ry: Math.atan2(dx, dz) * 180 / Math.PI, rx: -Math.atan2(dy, Math.hypot(dx, dz)) * 180 / Math.PI }, R.G), m = el("m-group", { sz: L, sx: 0.2, sy: 0.2 }, g);
          model("icr_beam", {}, m); tween(m, "sx", 0.2, 1.6, 140, "easeOutQuad"); tween(m, "sy", 0.2, 1.6, 140, "easeOutQuad");
          later(520, () => { tween(m, "sx", 1.6, 0.05, 260, "easeInQuad"); tween(m, "sy", 1.6, 0.05, 260, "easeInQuad"); later(280, () => g.remove()); });
          Lf(140, () => burst(c2, 1.5, true)); });
        Lf(W + 600, () => handHome(h, 1400));
      }
      function swipe(h, T, t, W) {
        const step = Math.max(170, 900 / Math.sqrt(T.length)), sd = (a, b) => ((a - b + 540) % 360) - 180;
        const span = T.length > 1 ? sd(T[T.length - 1].a, T[0].a) : 20, dir = span >= 0 ? 1 : -1, r = T[0].RG.r;
        const at = (p, tt, back) => { const c = ppos(p, tt), a = (p.a - dir * (back || 0)) * Math.PI / 180, rr = Math.hypot(c[0], c[2]) + (back ? 3 : 0); return [rr * Math.sin(a), c[1] + 1.0, rr * Math.cos(a)]; };
        T.forEach((p, i) => { p.warn.at = t + W + (i + 1) * step; p.warn.swipe = true; });
        // wind-up: the hand flies out to just before the first platform, level with it, and draws back - frost streaming off it
        handTo(h, at(T[0], t + W, 14), W * 0.55);
        const glow = el("m-group", { y: 1.2, sx: 0.1, sy: 0.1, sz: 0.1 }, h.bob), gs = el("m-group", {}, glow); anim(gs, "ry", 0, 360, 700); model("icr_wisp", {}, gs);
        ["sx", "sy", "sz"].forEach((a) => tween(glow, a, 0.1, 1.8, W * 0.9, "easeInQuad")); later(W + T.length * step + 600, () => { if (glow.parentNode) glow.remove(); });
        Lf(W * 0.6, () => handTo(h, at(T[0], t + W, 22), W * 0.4 - 50, "easeOutCubic"));          // the draw-back
        { const c0 = ppos(T[0], t); pose("ry", clamp(Math.atan2(c0[0], c0[2]) * 180 / Math.PI, -60, 60), W * 0.7); pose("rz", -dir * 6, W * 0.7); }
        Lf(W * 0.45, () => sfx("df_wind.mp3", 0.7));
        // the swing: flat across the ring, through each platform at chest height. A solid (invisible) palm rides with it and really shoves
        Lf(W, () => {
          const push = el("m-cube", { collide: "true", "cast-shadows": "false", color: "#000000", opacity: 0, y: 0.75 / BS, width: 2.8 / BS, height: 1.5 / BS, depth: 9.5 / BS }, h.bob);
          T.forEach((p, i) => Lf(i * step, () => { if (!push.parentNode) return; push.setAttribute("ry", r3(p.a)); handTo(h, at(p, now() + step), step, "linear"); }));
          Lf(T.length * step, () => { const L = T[T.length - 1]; handTo(h, at(L, now(), -16), 450, "easeOutQuad"); later(450, () => push.remove()); });
        });
        Lf(W + T.length * step + 700, () => { handHome(h, 1500); pose("ry", 0, 1500); pose("rz", 0, 1500); });
      }
      function knock(p) {                              // her swipe passes over a platform: whoever is standing on it goes flying into the spikes
        const t = now(), c = ppos(p, t); let n = 0;
        p.on.forEach((at, id) => { const q = R.P.get(id); if (!q || q.st !== "in" || q.surf !== p.on || t < q.grace) return;
          const a = p.a * Math.PI / 180, d = rand(5, 9); q.surf = null; freeze(q, null, c[0] + d * Math.sin(a), c[2] + d * Math.cos(a)); n++; });
        burst([c[0], c[1] + 1, c[2]], n ? 1.6 : 0.9, n > 0); if (n) sfx("df_shatter.mp3", 0.6);
      }
      function attack(kind) {
        const t = now(), d = D(), up = R.plats.filter((p) => !p.gone && !p.warn && !p.safe); if (!up.length) return "NO PLATFORMS TO HIT";
        const k = kind || pick(["slam", "slam", "slam", "swipe", "swipe", "swipe", "swipe", "sweep", "crowd", "lance"]);       // (icicles only when the host sends them)
        let n = Math.max(2, Math.round(up.length * (d.frac + 0.04 * (R.stage - 1)))); n = Math.min(n, Math.floor(up.length * 0.45));
        let T;
        if (k === "crowd") T = up.slice().sort((a, b) => b.on.size - a.on.size).slice(0, n);
        else if (k === "rain") T = up.slice().sort((a, b) => ppos(b, t)[1] - ppos(a, t)[1]).slice(0, n);
        else if (k === "sweep") { const a0 = rand(0, 360); T = up.filter((p) => { const da = ((p.a - a0) % 360 + 360) % 360; return da < 110; }).sort((p, q) => (((p.a - a0) % 360 + 360) % 360) - (((q.a - a0) % 360 + 360) % 360)).slice(0, Math.round(n * 1.4)); }
        else if (k === "swipe") {                         // the busiest platform, and its ring-mates within 50 degrees either side, in the order her hand passes them
          const c = up.slice().sort((a, b) => b.on.size - a.on.size || R0() - 0.5)[0], sd = (a, b) => ((a - b + 540) % 360) - 180, dir = R0() < 0.5 ? 1 : -1;
          T = up.filter((p) => p.ring === c.ring && Math.abs(sd(p.a, c.a)) <= 50).sort((p, q) => dir * (sd(p.a, c.a) - sd(q.a, c.a))); }
        else if (k === "lance") { T = R.lances.filter((p) => !p.warn).slice(); shuffle(up).forEach((p) => { if (T.length < n && !T.includes(p)) T.push(p); }); }
        else T = shuffle(up).slice(0, n);
        if (k === "slam" || k === "lance") { const occ = (p) => p.on.size + (p.lance ? 2 : 0); const L = T.slice().sort((a, b) => occ(b) - occ(a)); T = L.slice(0, Math.min(2, L.length)); }    // one platform per fist - the busiest
        if (!T.length) return "NO PLATFORMS TO HIT";
        const W = d.warn * 1000 / (R.stage === 3 ? 1.15 : 1);
        T.forEach((p) => mark(p, t + W, "warn"));
        { const c0 = ppos(T[0], t); let a = Math.atan2(c0[0], c0[2]) * 180 / Math.PI; a = clamp(a, -75, 75); pose("ry", a, 700); Lf(W + 900, () => pose("ry", 0, 1600)); }
        const [hl, hr] = R.hands, side = (p) => (ppos(p, t)[0] < 0 ? hl : hr);
        if (k === "slam" || k === "lance") {             // the two nearest-to-a-hand targets get her fists, the rest get icicles
          const byL = T.slice().sort((p, q) => ppos(p, t)[0] - ppos(q, t)[0]), fl = byL[0], fr = byL[byL.length - 1];
          slam(hl, fl, t, W); if (fr !== fl) slam(hr, fr, t, W);
          pose("rx", 7, W * 0.5); Lf(W - 300, () => pose("rx", -4, 300, "easeInCubic")); Lf(W + 600, () => pose("rx", 0, 1400));
        } else if (k === "rain") {                       // arms raised, the icicles form over the highest platforms
          R.hands.forEach((h, i) => handTo(h, [(i ? 1 : -1) * 7 * BK, 46 * BK, 2 * BK], 650, "easeInCubic"));                 // both fists punch the sky
          Lf(650, () => { burst([0, 58 * BK, 2 * BK], 6 * BK, true); shock([0, 56 * BK, 2 * BK], 4, 60, 1100, 3); }); T.forEach((p) => Lf(700, () => icicle(p, t, W)));
          pose("rx", -9, W * 0.4); Lf(W - 500, () => { pose("rx", 5, 500, "easeInCubic"); R.hands.forEach((h, i) => handTo(h, [(i ? 1 : -1) * 13 * BK, 20 * BK, 7 * BK], 500, "easeInCubic")); });
          Lf(W + 600, () => { pose("rx", 0, 1300); R.hands.forEach((h) => handHome(h, 1300)); });
        } else if (k === "crowd") {                      // frost beams from her palms to the fullest platforms
          T.forEach((p, i) => { const h = i % 2 ? hr : hl; if (i < 2) beam(h, p, t, W); else Lf(W - 140, () => { const a = handW(h), c = ppos(p, now()); burst(c, 1.5, false); }); });
          pose("ry", ppos(T[0], t)[0] < 0 ? -18 : 18, W * 0.6); Lf(W + 600, () => pose("ry", 0, 1500));
        } else if (k === "swipe") {                      // SIDE SWIPE: she draws a hand back level with a ring of platforms, then swings it flat across them -
          swipe(side(T[0]), T, t, W);                     // anyone still standing on one when it passes is slapped off into the spikes (JUMP over it, or get off)
        } else if (k === "sweep") {                      // one arm swings across a whole side: the platforms burst one after another as it passes
          const h = side(T[0]), SW = Math.min(1600, 260 * T.length), t0 = W - SW;
          const c0 = ppos(T[0], t + t0); handTo(h, [c0[0], c0[1] + 6 * HK, c0[2]], t0 * 0.8);
          T.forEach((p, i) => { const at = t + t0 + (i + 1) * SW / T.length; p.warn.at = at;
            Lf(t0 + i * SW / T.length, () => { const c = ppos(p, at); handTo(h, [c[0], c[1] + 1.8 * HK, c[2]], SW / T.length, "linear"); Lf(SW / T.length, () => burst(c, 1.5, i % 2 === 0)); }); });
          const a0 = Math.atan2(c0[0], c0[2]) * 180 / Math.PI; pose("ry", clamp(a0, -40, 40), t0); Lf(W + 500, () => { pose("ry", 0, 1600); handHome(h, 1600); });
        }
        R.lastAtk = k; sfx("df_crack.mp3", 0.5);
        { const on = T.reduce((s, p) => s + p.on.size, 0), w = Math.round(W / 1000), who = on ? " - " + on + " standing on them" : "";
          const C = { slam: ["slam", "FIST SLAM", "Her fists come down on " + T.length + " platform" + (T.length > 1 ? "s" : "") + who + ". Get off the thorn mark - then jump ON her fist while it is down to hurt her!"],
                      lance: ["slam", "FIST SLAM ON THE GOLD", "She is going for the gold lance platforms" + who + ". Get off - then jump ON her fist to hurt her!"],
                      swipe: ["swipe", "SIDE SWIPE", "Her hand swings flat across " + T.length + " platforms in one ring" + who + ". JUMP when it reaches you, or get off!"],
                      sweep: ["sweep", "ARM SWEEP", "One whole side bursts in a row - " + T.length + " platforms" + who + ". Get off the thorn marks!"],
                      crowd: ["crowd", "BLIGHT BEAMS", "She aims at the " + T.length + " busiest platforms" + who + ". Spread out!"],
                      rain: ["rain", "ICICLES", "Icicles over the " + T.length + " highest platforms" + who + ". Get off the thorn marks!"] }[k];
          if (C) { banner(C[0], W + 1500); call(C[0], C[1], C[2], 2, W + 800, t + W); } }
        return "SHE ATTACKS: " + k.toUpperCase() + " (" + T.length + " PLATFORMS)";
      }
      // FROST WAVE: she rises, arms spread, the halo spins up - and a sheet of frost climbs out of the spike floor. Every platform still
      // below its surface when it peaks shatters (anyone on one is frozen). Climb high!
      const WAVE_H = 10.5;
      function nova() {
        if (R.nova || R.storm) return "SHE IS ALREADY CASTING"; const t = now(), at = t + D().novaWarn * 1000;
        R.nova = { at }; banner("nova", D().novaWarn * 1000 + 2500); sfx("df_whiteout.mp3", 0.9); R.lastAtk = "nova";
        call("nova", "BLIGHT WAVE", "Frost is rising out of the floor - CLIMB HIGH! Every platform below " + WAVE_H + " m shatters when it peaks.", 3, at - t + 1500, at);
        if (R.tide) R.tide.remove(); const tide = R.tide = el("m-group", { y: -0.8 }, R.G); model("icr_tide", {}, tide); tween(tide, "y", -0.8, WAVE_H, at - t, "easeInOutSine");
        const W = at - t; pose("y", BODY_Y + 2.2, W * 0.8); pose("rx", -8, W * 0.8); R.hands.forEach((h, i) => handTo(h, [(i ? 1 : -1) * 17 * BK, 27 * BK, 1 * BK], W * 0.7));
        tween(R.spin2, "rz", 0, 720, W, "easeInCubic"); tween(R.halo, "sx", 1, 1.25, W, "easeInQuad"); tween(R.halo, "sy", 1, 1.25, W, "easeInQuad");
        Lf(W - 260, () => { pose("y", BODY_Y - 0.8, 260, "easeInCubic"); pose("rx", 6, 260, "easeInCubic"); R.hands.forEach((h, i) => handTo(h, [(i ? 1 : -1) * 11 * BK, 4 * BK, 9 * BK], 260, "easeInCubic")); });
        Lf(W + 900, () => { pose("y", BODY_Y, 1600); pose("rx", 0, 1600); R.hands.forEach((h) => handHome(h, 1600)); tween(R.halo, "sx", 1.25, 1, 1200); tween(R.halo, "sy", 1.25, 1, 1200); });
        return "BLIGHT WAVE IN " + Math.round(D().novaWarn) + " s - CLIMB ABOVE " + WAVE_H + " m";
      }
      function wave(ms, s) { [[0.4, 1], [9, 1.6], [19, 1.3]].forEach(([y, sy]) => shock([0, y, 0], 8, 104, ms, sy * s)); burst([0, 20 * BK, 4 * BK], 4 * BK, false); }
      function storm() {
        if (R.storm || R.nova) return "SHE IS ALREADY CASTING"; const at = now() + D().warn * 1000 + 2000;
        R.plats.forEach((p) => { if (!p.gone) { mark(p, at, "warn"); if (p.warn) p.warn.at = at + 99999; } }); R.storm = { at }; banner("storm", 12000); sfx("df_whiteout.mp3"); R.lastAtk = "storm";
        call("storm", "SHATTER STORM", "EVERY platform breaks - everyone glides until they come back. Steer away from the spike floor!", 3, at - now() + 3000, at);
        const W = at - now(); pose("rx", -14, W * 0.85); pose("y", BODY_Y + 1.5, W * 0.85); R.hands.forEach((h, i) => handTo(h, [(i ? 1 : -1) * 7 * BK, 40 * BK, -1 * BK], W * 0.8));
        tween(R.spin2, "rz", 0, -1080, W, "easeInCubic");
        Lf(W - 300, () => { pose("rx", 9, 300, "easeInCubic"); pose("y", BODY_Y - 1, 300, "easeInCubic"); R.hands.forEach((h, i) => handTo(h, [(i ? 1 : -1) * 14 * BK, 2 * BK, 8 * BK], 300, "easeInCubic")); });
        Lf(W + 1200, () => { pose("rx", 0, 1800); pose("y", BODY_Y, 1800); R.hands.forEach((h) => handHome(h, 1800)); });
        return "SHATTER STORM - EVERY PLATFORM BREAKS";
      }
      // ice wisps: hunt players standing on platforms; touch = frozen right there
      function wisps(count) {
        const t = now(), n = count || Math.max(2, Math.round(R.n / 10 * D().wisps));
        R.hands.forEach((h, i) => handTo(h, [(i ? 1 : -1) * 9 * BK, 22 * BK, 12 * BK], 700)); pose("rx", 5, 700); Lf(1800, () => { pose("rx", 0, 1400); R.hands.forEach((h) => handHome(h, 1400)); });
        for (let i = 0; i < n; i++) { const hw = handW(R.hands[i % 2]), a = i * 360 / n + rand(-15, 15), [x, z] = [hw[0] + rand(-1.5, 1.5), hw[2] + rand(-1, 1)], y = hw[1] + rand(-1, 1);
          // an ICE WRAITH (red eyes, claws out, glowing): it turns to face whoever it hunts and bobs as it floats
          const g = el("m-group", { x, y, z }, R.G), s = el("m-group", { ry: a }, g), bob = el("m-group", {}, s); anim(bob, "y", -0.25, 0.25, 1300, { pingPong: true, easing: "easeInOutSine" });
          model("icr_wisp", { sx: 1.15, sy: 1.15, sz: 1.15 }, bob);
          const [ox, oz] = polar(a, 34), oy = rand(12, 24);                 // they stream out of her hands to the edge of her space, then hunt
          tween(g, "x", x, ox, 1300, "easeOutCubic"); tween(g, "y", y, oy, 1300, "easeOutCubic"); tween(g, "z", z, oz, 1300, "easeOutCubic");
          R.wisps.push({ g, s, ry: a, x: ox, y: oy, z: oz, until: t + rand(19000, 23000), next: t + 1400 + i * 90 }); }
        banner("wisps", 5000); sfx("df_pop.mp3", 0.8); R.lastAtk = "wisps";
        call("wisps", n + " ROOT WRAITHS", "Glowing red-eyed spirit wisps hunt whoever stands still on a platform - keep jumping from platform to platform for 20 s!", 2, 8000);
        return n + " ROOT WRAITHS";
      }
      function clearWisps() { R.wisps.forEach((w) => w.g.remove()); R.wisps = []; }
      function stepWisp(w, t) {
        let best = null, bd = 1e9;
        R.P.forEach((q) => { if (q.st !== "in" || t < q.grace || q.plat < 0) return; const p = R.plats[q.plat]; if (!p || p.gone || q.surf !== p.on) return;
          const c = ppos(p, t, q.lx, q.lz), d = Math.hypot(c[0] - w.x, c[1] + 1 - w.y, c[2] - w.z); if (d < bd) { bd = d; best = [q, c, p]; } });
        if (!best) return;
        const [q, c, p] = best, step = D().wspeed * stageMul() * 0.5;
        if (bd < 1.8) { freeze(q, p, q.lx, q.lz); w.until = 0; return; }
        const f = Math.min(1, step / bd), nx = w.x + (c[0] - w.x) * f, ny = w.y + (c[1] + 1 - w.y) * f, nz = w.z + (c[2] - w.z) * f;
        { let to = Math.atan2(c[0] - w.x, c[2] - w.z) * 180 / Math.PI; to = w.ry + ((to - w.ry + 540) % 360) - 180; if (Math.abs(to - w.ry) > 4) { tween(w.s, "ry", w.ry, to, 450, "easeOutQuad"); w.ry = to; } }      // (it turns to face its prey)
        tween(w.g, "x", w.x, nx, 500, "linear"); tween(w.g, "y", w.y, ny, 500, "linear"); tween(w.g, "z", w.z, nz, 500, "linear"); w.x = nx; w.y = ny; w.z = nz;
      }

      // ---------------------------------------------------------------- the fight
      function fightStart() {
        const t = now(); let n = 0;
        (R.pos || new Map()).forEach((p, id) => { if (Math.hypot(p[0], p[2]) < ARENA - 1 && p[1] > -2 && p[1] < 40) player(id); });     // everyone in the arena counts, moving or not
        // in the raid: anyone seen in the last 20 s, AND anyone whose last touch was the arena (a platform, or the floor) - standing still sends no
        // events in Otherside, so a player waiting quietly on the floor or a platform still counts (and the floor ones get a lift just below)
        R.P.forEach((q) => { if (t - q.seen < 20000 || q.last || q.plat === -1 || q.plat >= 0) { q.st = "in"; q.grace = t + ARM_GRACE; n++; } else q.st = "spec"; });
        const docks = [];                                // still on the floor as the spikes arm? an ice lift picks them up (one lift per little crowd)
        // (anyone who last landed on a platform or a cell roof is on it - a rising platform can send a stray "end" and the position probe can be out of date: no lift for them)
        R.P.forEach((q) => { if (q.st !== "in" || q.surf || q.last || q.plat >= 0 || q.plat === -2) return; const p = R.pos && R.pos.get(q.id), x = p ? p[0] : q.x, y = p ? p[1] : q.y, z = p ? p[2] : q.z; if (y > 1.5) return;
          let L = docks.find((d) => Math.hypot(d.x - x, d.z - z) < 2.2); if (!L) { L = { x, z, dur: lift(x, z, 0) }; docks.push(L); } q.grace = t + L.dur + 7000; });
        R.tabs.forEach(([g, a]) => { const [x, z] = polar(a, TAB_R); tween(g, "x", +g.getAttribute("x"), x, 2500); tween(g, "z", +g.getAttribute("z"), z, 2500); });
        R.bars = R.bars.concat(CEN_SPOTS.map((a) => { const [x, z] = polar(a, CEN_R), g = el("m-group", { x, y: CEN_Y - 1.5, z, ry: a, sx: CEN_S, sy: CEN_S, sz: CEN_S }, R.G); model("icr_hpframe", {}, g); const f = el("m-group", { x: -12.1, sx: 1 }, g); model("icr_hpfill", {}, f); return f; }));
        for (let j = 0; j < 52; j++) { const a = j * 360 / 52; PAD({ x: 101.8 * Math.sin(a * Math.PI / 180), y: 30, z: 101.8 * Math.cos(a * Math.PI / 180), ry: a, width: 12.8, height: 62, depth: 1.2 }, R.G); }
        R.n = n; R.ph = "fight"; R.fightAt = t; R.armed = true; musicOn(); R.hpMax = R.hp = Math.max(12, Math.round(Math.max(n, 4) * D().hp)); lifeBar();
        R.nLances = clamp(Math.round(n / 12 * D().lit) + 1, 2, 8); for (let i = 0; i < R.nLances; i++) lightLance();
        R.nextAtk = t + 8000; R.nextWisp = t + 25000; R.nextNova = t + D().nova * 750; R.nextBeacon = t + D().beacon * 1000; R.storms = D().storms;
        banner("fight"); sfx("df_go.mp3");
        call("fight", "FIGHT!", n + " raiders vs the Root Guardian - its life " + R.hpMax + ", " + R.nLances + " gold lances. Stand on the gold platforms to charge the lances, get off any platform with a thorn mark.", 3, 8000);
        hostMsg("THE RAID HAS BEGUN - " + n + " RAIDERS, ITS LIFE " + R.hpMax + ", " + R.nLances + " LANCES");
      }
      function tick() {
        if (!R) return; R.tk = later(250, tick);
        const t = now(), d = D(), fight = R.ph === "fight";
        if (R.ph === "board") {
          if (!R.spikes && t >= R.boardEnd - ARM_MS) { R.spikes = model("icr_spikes", { sy: 0.03 }, R.G); tween(R.spikes, "sy", 0.03, 1, ARM_MS - 800, "easeInCubic"); banner("spikes"); sfx("df_crack.mp3"); rise(t); call("spikes", "THORNS IN 10 s", "Everyone onto a platform NOW - the floor turns to thorns and the platforms rise.", 4, ARM_MS, R.boardEnd); }
          if (t >= R.boardEnd) fightStart();
        }
        // platforms
        R.plats.forEach((p) => {
          if (p.leg && t >= p.leg.t0 + p.leg.dur) { p[p.leg.k] = p.leg.to; p.leg = null; p.pause = Math.max(p.hold || 0, t + rand(500, 3200) / (d.speed * stageMul())); }
          if (p.gone) { if (fight && t >= p.back && !R.nova && !R.storm) regen(p); return; }
          if (!p.mot && !p.leg && t >= p.pause && fight) startLoop(p, t);
          if (p.warn && t >= p.warn.at) { if (p.warn.swipe) { unmark(p, "warn"); knock(p); } else shatter(p, 0, true); }
          p.on.forEach((at, id) => { const q = R.P.get(id); if (!q || q.last !== p.on) p.on.delete(id); });
        });
        if (!fight) return;
        // the nova and the storm land
        if (R.nova && t >= R.nova.at) { wave(1800, 1.0); R.plats.forEach((p) => { if (p.gone || ppos(p, t)[1] > WAVE_H + 0.4) return; const d = Math.hypot(p.hx, p.hz); Lf((d - 30) / 70 * 1100, () => shatter(p, 6000, true)); });
          const tide = R.tide; later(1400, () => { if (tide.parentNode) { tween(tide, "y", WAVE_H, -0.8, 2600, "easeInQuad"); later(2700, () => tide.remove()); } }); R.nova = null; sfx("df_shatter.mp3"); R.nextAtk = t + 9000; R.nextNova = t + d.nova * 1000 / stageMul(); }
        if (R.storm && t >= R.storm.at) { wave(1500, 1.4); R.plats.forEach((p) => { const d = Math.hypot(p.hx, p.hz); Lf((d - 30) / 70 * 1800, () => shatter(p, 5000, true)); }); R.storm = null; sfx("df_shatter.mp3"); R.nextAtk = t + 10000; }
        // lances charge (1 alone, faster with up to 4 people on it) or drain
        R.lances.slice().forEach((p) => { const L = p.lance; let k = 0;
          p.on.forEach((at, id) => { const q = R.P.get(id); if (q && q.st === "in" && q.last === p.on) { k++; L.by.set(id, t); } });       // gold: you count until you land somewhere else
          L.by.forEach((at, id) => { if (t - at > 3000) L.by.delete(id); });
          L.charge = clamp(L.charge + (k ? 0.25 / CHARGE_S * (1 + 0.6 * (Math.min(k, 4) - 1)) : -0.25 / (CHARGE_S * 1.5)), 0, 1);
          const show = 0.35 + 0.65 * L.charge; if (Math.abs(show - L.shown) > 0.12 || (L.charge === 0 && L.shown > 0.35)) { ["sx", "sy", "sz"].forEach((a) => tween(L.sp, a, L.shown, show, 500, "easeOutQuad")); L.shown = show; }      // (fewer, longer steps: same look, a third of the network traffic)
          const lit = Math.floor(L.charge * 6 + 1e-6); if (lit !== L.lit) { L.pips.forEach((pg, j) => { const want = j < lit ? 1 : 0.05, was = j < L.lit ? 1 : 0.05; if (want !== was) tween(pg, "sy", was, want, 200, want > 0.5 ? "easeOutBack" : "easeInQuad"); }); if (lit > L.lit) sfx("df_pop.mp3", 0.25); L.lit = lit; }
          if (L.charge >= 1) fire(p); });
        R.hands.forEach((h) => { if (!h.vuln || t > h.vuln || t < h.tickAt) return; h.tickAt = t + 500; const on = [];
          h.on.forEach((at, id) => { const q = R.P.get(id); if (q && q.st === "in" && q.last === h.on) on.push(q); else if (!q || q.last !== h.on) h.on.delete(id); });
          if (!on.length) return; const dmg = 0.15 * Math.min(on.length, 4); on.forEach((q) => { q.dmg += dmg / on.length; }); burst(handW(h), 0.9, false); hurt(dmg); });
        // (a lance that finds no free platform - a storm, every platform warned - tries again next tick instead of being lost for good: losing them all
        // left her unbeatable on 2 life in testing. And if the count ever drifts, the missing ones are queued again.)
        R.relight = R.relight.filter((at) => { if (t >= at && R.lances.length < R.nLances) return !lightLance(); return true; });
        if (R.lances.length + R.relight.length < R.nLances) R.relight.push(t + RELIGHT_MS);
        // rescues: friends on a frozen player's gold roof
        R.cells.forEach((c) => { let k = 0; const by = [];
          c.roof.forEach((at, id) => { const r = R.P.get(id); if (r && r.st === "in" && r.last === c.roof) { k++; by.push(r); } else if (!r || r.last !== c.roof) c.roof.delete(id); });
          c.thaw = k ? c.thaw + 250 * Math.min(k, 3) : Math.max(0, c.thaw - 125); if (c.thaw >= THAW_MS) thaw(c.q, by, false); });
        if (R.hands) R.hands.forEach(freshHand);
        if (R.frz.length && t - (R.frzAt || 0) > 2500) { R.frzAt = t; const F = R.frz; R.frz = []; let up = 0; R.P.forEach((q) => { if (q.st === "in") up++; });      // (frozen players, told in batches)
          call("frozen", F.length + " TANGLED", ids(F) + (F.length > 1 ? " are" : " is") + " tangled - " + up + " still up. Land on a tangled friend's gold roof for 2 s to free them.", 1, 4500); }
        if (R.mus && R.mus.follow && (R.tickN = (R.tickN || 0) + 1) % 3 === 0) followEars(t);      // (every 0.75 s)
        // wisps
        R.wisps = R.wisps.filter((w) => { if (t >= w.until) { tween(w.g, "sy", 1, 0.02, 300, "easeInQuad"); later(320, () => w.g.remove()); return false; } if (t >= w.next) { w.next = t + 500; stepWisp(w, t); } return true; });
        // the beacon
        if (R.beacon && t >= R.beacon.until) { const g = R.beacon.g; tween(g, "sy", 1, 0.02, 500, "easeInQuad"); later(520, () => g.remove()); R.beacon = null; R.nextBeacon = t + d.beacon * 1000; }
        // her attacks
        if (!R.paused && !R.nova && !R.storm) {
          if (t >= R.nextWisp) { wisps(); R.nextWisp = t + rand(30000, 40000) / stageMul(); }
          else if (t >= R.nextAtk) { attack(); R.nextAtk = t + d.every * 1000 / stageMul() * rand(0.85, 1.15); }
          if (!R.beacon && t >= R.nextBeacon && R.dead) lightBeacon(false);      // (only when somebody is frozen - with nobody to free it was pointless)
        }
        // who is still up
        let alive = 0, dead = 0; R.P.forEach((q) => { if (q.st === "in") { if (q.last || q.cell || t - q.seen < 90000) alive++; } else if (q.st === "dead") dead++; }); R.alive = alive; R.dead = dead;      // (an "in" player with no platform under them, unheard of for 90 s, has wandered off)
        if (alive && dead && alive <= Math.max(1, Math.round((alive + dead) * 0.15)) && !R.beacon && t - R.lastChance > 45000) { R.lastChance = t; lightBeacon(true); }
        if (!alive && dead) { R.wipe = R.wipe || t + 2500; if (t >= R.wipe) finish("lost"); } else R.wipe = 0;          // everyone still in the raid is frozen (counted at the start or joined later)
        if (!alive && !dead) { R.empty = R.empty || t + 60000; if (t >= R.empty) finish("lost"); } else R.empty = 0;     // nobody left in the raid at all for a minute: it ends
      }
      function drop(id) { if (!R) return; if (R.mus) earDrop(R.mus, id); const q = R.P.get(id); if (!q) return; dropCell(q); R.P.delete(id); }

      // ---------------------------------------------------------------- the remote
      function snapshot() {
        const top = []; R.P.forEach((q) => { if (q.st === "in" || q.st === "dead") top.push([q.id, Math.round(q.dmg * 10) / 10, q.rescues + q.revs, q.st === "dead" ? 1 : 0, q.deaths]); });
        top.sort((a, b) => b[1] - a[1] || b[2] - a[2]);
        return { ph: R.ph, diff: DIFF, hp: Math.ceil(R.hp), hpMax: R.hpMax, stage: R.stage, n: R.n, alive: R.alive || 0, dead: R.dead || 0, seen: R.P.size, plats: R.plats.filter((p) => !p.gone).length,
                 lances: R.lances.length, wisps: R.wisps.length, nova: !!R.nova, armed: R.armed, beacon: !!R.beacon, paused: !!R.paused, last: R.lastAtk || "", t: Math.round((now() - (R.fightAt || R.t0)) / 1000),
                 board: R.ph === "board" ? Math.max(0, Math.round((R.boardEnd - now()) / 1000)) : 0, top: top.slice(0, 15),
                 ev: R.ev.slice(-14), ban: R.banKind, call: R.call && now() < R.call.until ? { n: R.call.n, k: R.call.k, h: R.call.h, m: R.call.m, p: R.call.p, left: R.call.at ? Math.max(0, Math.ceil((R.call.at - now()) / 1000)) : -1 } : null };
      }
      function cmd(parts) {
        const a = String(parts[1] || "").toLowerCase(), b = String(parts[2] || "").toLowerCase();
        if (a === "start") return start(b);
        if (a === "now") {                               // START NOW: no boarding - the arena opens and the spikes arm 10 s later (anyone left on the floor gets a lift)
          if (R && R.ph !== "board") return "THE FIGHT IS ALREADY ON"; const m = R ? "" : start(b);
          R.boardEnd = Math.min(R.boardEnd, now() + ARM_MS); return "RAID STARTING NOW - THORNS IN 10 s";
        }
        if (DIFFS[a]) { DIFF = a; return "RAID DIFFICULTY: " + a.toUpperCase(); }
        if (a === "music") return musicCmd(b, String(parts[3] || ""));
        if (a === "sound") { SFX = b !== "off"; return "RAID SOUNDS " + (SFX ? "ON" : "OFF"); }
        if (a === "rules") return R ? "THE RULES ARE ON THE ARENA'S RIM" : rules(b ? b !== "off" : !RULES);
        if (!R) return "NO RAID IS RUNNING - SEND raid start";
        if (a === "close") {                             // after a win or a loss: 10 s warning, then the arena folds and the castle comes back
          if (R.ph !== "won" && R.ph !== "lost") return R.ph === "fight" || R.ph === "board" ? "THE RAID IS STILL ON - USE raid stop TO END IT" : "ALREADY CLOSING";
          R.ph = "closing"; R.banUntil = 0; banner("fold"); call("fold", "THE ARENA FOLDS IN 10 s", "Tell everyone to walk to the middle of the arena now - it folds back into the cave.", 5, 10000, now() + 10000);
          later(10000, () => { if (R && R.ph === "closing") cleanup(false); }); return "THE ARENA FOLDS IN 10 s - EVERYONE TO THE MIDDLE"; }
        if (a === "stop") { if (R.ph === "folding") return "ALREADY FOLDING"; const ph = R.ph; R.ph = "stopping"; clearWisps(); R.P.forEach((q) => dropCell(q)); cleanup(true); return "RAID STOPPED - THE ARENA CLOSES" + (ph === "fight" ? " (NOBODY WINS)" : ""); }
        if (a === "go") { if (R.ph !== "board") return "THE FIGHT IS ALREADY ON"; R.boardEnd = Math.min(R.boardEnd, now() + ARM_MS); return "THORNS IN 10 s - THE FIGHT STARTS"; }
        if (a === "more") { if (R.ph !== "board" || R.spikes) return "TOO LATE - THE PLATFORMS ARE ALREADY RISING"; R.boardEnd += 15000; return "+15 s OF BOARDING"; }
        if (R.ph !== "fight") return "WAIT FOR THE FIGHT TO START";
        if (a === "attack") return attack(["slam", "swipe", "rain", "sweep", "crowd", "lance"].includes(b) ? b : null);
        if (a === "wisps") return wisps();
        if (a === "storm") return storm();
        if (a === "beacon") return lightBeacon(false);
        if (a === "revive" || a === "rescue") {          // the host's RESCUE EVERYONE: every frozen player is freed, and anyone stuck on the floor gets an ice lift
          if (R.ph !== "fight") return "ONLY DURING THE FIGHT";
          const t = now(), stuck = []; let up = 0;
          R.P.forEach((q) => { if (q.st === "in") stuck.push(q); });                 // (only those already up: the frozen get their own lift when freed)
          const r = reviveAll(null);
          stuck.forEach((q) => { if (q.st !== "in" || REMOTES.has(q.id) || q.last || q.cell || q.plat !== -1 || !q.posAt || typeof q.x !== "number") return;
            q.liftAt = t; const d = lift(q.x, q.z, 0); q.grace = Math.max(q.grace, t + d + 2000); up++; });
          if (up) call("rescue", "LIFTS SENT", up + " player" + (up > 1 ? "s" : "") + " stuck on the floor got a root lift.", 2, 5000);
          return (r === "NOBODY IS TANGLED" ? "NOBODY WAS TANGLED" : r) + (up ? " + " + up + " LIFTED OFF THE FLOOR" : ""); }
        if (a === "pause") { R.paused = true; return "ITS ATTACKS ARE PAUSED"; }
        if (a === "resume") { R.paused = false; R.nextAtk = now() + 2500; return "ITS ATTACKS RESUME"; }
        if (a === "hp+") { R.hp = clamp(R.hp + Math.ceil(R.hpMax * 0.1), 1, R.hpMax); lifeBar(); return "ITS LIFE: " + R.hp + " / " + R.hpMax; }
        if (a === "hp-") { hurt(Math.ceil(R.hpMax * 0.1)); return R && R.ph === "fight" ? "ITS LIFE: " + R.hp + " / " + R.hpMax : "IT IS DEFEATED"; }
        return "RAID: start [easy|normal|hard|brutal] / now [easy|normal|hard|brutal] / go / more / stop / easy / normal / hard / brutal / attack [slam|swipe|crowd|rain|sweep|lance] / wisps (spirit wisps) / storm / beacon / revive / pause / resume / hp+ / hp- / rules on|off / sound on|off / music on|off|up|down|vol N";
      }
      window.addEventListener("disconnected", guard((e) => drop(e.detail && e.detail.connectionId)));
      if (typeof window !== "undefined" && window.__ICE_TEST) window.__ICE_TEST.raid = () => R;          // (offline tests only)
      return { cmd, rules, state: () => Object.assign({}, R ? (["won", "lost"].includes(R.ph) && LAST ? LAST : snapshot()) : LAST ? LAST : { ph: "idle" }, { diff: DIFF, sfx: SFX, rules: !!RULES, music: MUS.on, mvol: MUS.pct, ears: R && R.mus ? R.mus.ears.size : 0 }) };
    })();
