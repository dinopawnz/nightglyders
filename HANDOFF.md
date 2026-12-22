# NightGlyders Hometree: handoff for the next AI

Last updated: 2026-11-29 (evening). Current build: **v9** (`?v=9`). v9 = the user's first in-game test of v8 fixed (section 7c - READ IT FIRST).

## 1. What this is

This is an **MML build for Otherside (ODK)** made for the NightGlyders NFT collection.

**The world:**
- A floating island under a night sky.
- A huge Pandora "Hometree"-style tree that works like a city in a tree:
  - an elevator up the hollow trunk;
  - treehouse pods, decks with beds and hearths, and a lodge in the crown.
- Glide-able branches that light up when touched.
- A cave under the island with the **Roost Rush** mini-game, which is played on perches that rise.
- A host remote (`nightglyders_remote.html`), the same style as the user's "Spire" remote.

**The user:**
- On the OtherGames team.
- Wants plain, non-technical explanations and the simplest steps.
- Wants files delivered as chat attachments; don't save them to their computer.
- Tests everything in Otherside and sends screenshots.

**What the user cares about most:**
1. **The branches.** NightGlyders must be able to stand on branches, jump from branch to branch, and glide around them. This is "the most important part".
2. **Everything solid.** No walking through anything and no falling through floors. Floors must be flat and easy to walk on.
3. **It must look polished.** No floating shards, no stretched textures, no ugly bits sticking out.
4. **Test it yourself first.** Run lots of bots through the whole build before sending it.
5. **DONE in v8:** all floors and walls are our own hand-made models; Meshy is only decoration and hero pieces. See section 9.

## 2. Where things are

**GitHub:** `dinopawnz/nightglyders`, branch `main`.
- Raw base URL used by the build: `https://raw.githubusercontent.com/dinopawnz/nightglyders/main/`
- Repo root: the deliverables.
  - `nightglyders.html`: the MML document the user places in Otherside.
  - `nightglyders_remote.html`: the host remote.
  - `*.glb.gz` models and `*.mp3` sounds.
- `src/`: the whole build pipeline, copied from the working folder `/home/claude/ng`.
  - `src/scripts`: every script.
  - `src/test`: the jsdom page test.
  - `src/data`: layout and measurement JSON, plus the Meshy thumbnails `*_thumb.png`.
  - `src/data/v3`: per-model measurement JSON.
  - `src/tex` and `src/texcache`: tiling textures.
  - `src/fonts`: fonts.
  - `src/html`: the v1 core page, the remote core and config, and `package.json`.

**Not in the repo:**
- The Meshy source models (about 1 GB; `cave_wall` alone is 121 MB, over GitHub's file limit).
- The intermediate `meshy/v3/*_raw.glb` files.

The Meshy task ids are in `src/data/ids.json`, so the models can be downloaded again from the Meshy API with the user's key.
- **Never** write the key into a file. Pass it only as the `MESHY_KEY` environment variable.
- Ask the user before spending any credits.
- The user's API pool is tiny (about 21 credits). Their roughly 777 "agent" credits only work through the Meshy web agent in their Chrome.

**Working folder layout** (`/home/claude/ng`, if the session still has it):

| Folder | What's in it |
|---|---|
| `meshy/models` | Meshy originals |
| `meshy/v3` | Prepared models: `X_raw.glb` is the intermediate, `X.glb` is the finished file, `X_col.glb` is the collider, `X.json` holds measurements |
| `out2/` | Packed files to upload |
| `prev3/` | Renders |

To get the deliverable onto GitHub, copy `out2/*` into the repo and copy `nightglyders2.html` to `nightglyders.html`.

## 3. How to build (order matters)

All Blender scripts run with **`/home/claude/bvenv/bin/python`**. That is a Python with `bpy` and `mathutils` installed as modules, and each script does `import bpy` first. Plain `python3` is used for the rest.

1. **Prepare a model:**
   ```
   prep2.py -- <src.glb> <out> <tris> <pivot> 0 atlas <texsize>
   ```
   or:
   ```
   prep2.py -- ... tile <tex> <proj> <sx> <sy> <sz> <tile_m> <emis>
   ```
   - Always pass `0` as the 5th argument (coltris). Anything else overwrites our hand-made colliders.
   - Pivots, by model:

     | Pivot | Models |
     |---|---|
     | `top` | canopy, pod, lantern |
     | `base` | most models |
     | `center` | bridge, moth |
     | `+x` | limb_long |
   - The modes:
     - **atlas** keeps Meshy's own texture.
     - **tile** swaps it for a repeating texture.
2. **Finish the textures:**
   ```
   finish3.py name:mode:size[:lit]
   ```
   - The modes:
     - **atlas**: Meshy texture plus a glow map (emissive).
     - **tile**: repeating texture × vertex colours.
     - **hybrid** (new): Meshy colours on the atlas UVs plus the tiling bark normal map on the tile UVs. Used for the giant pieces.
   - `:lit` adds a `_lit` glowing copy. It is used for the branches, perches and pads that light up on touch.
3. **Cut the doorways into the trunk visuals:**
   ```
   CUTDIR=/home/claude/ng/meshy/v3/ RAW=_raw SUFFIXES= cut_doors.py -- <name> <out> <y0> <sxz> <sy> <ry> '<doors json>'
   ```
   - It removes stray cutter faces that lie outside the wood (it keeps the original mesh in a BVH and tests each face against it).
   - It gives the cut faces bark colour.
   - Pieces: `trunk_base -6 130 70 0`, `trunk_mid 72 148 74 25`, `crown_fork 200 124 82 0`.
4. **Layout:** `city.py` → `meshy/city.json`. It places everything (see section 4).
5. **Trunk collider:** `trunk_proxy.py` → `trunk_col` plus `trunk_profile.json`.
   - `city.py` reads `trunk_profile.json` and `trunk_proxy.py` reads `city.json`. Run them twice; the result settles.
6. **Crown gate:** `scripts/rebuild_gate.sh` runs, in order:
   - `city.py`
   - `limb_cut.py`
   - `finish3.py` on `limb_long_c`
   - `trunk_proxy.py`
   - the crown notch cut
   - `finish3.py` on the crown
   - `make_mml.py`
7. **Other colliders:**
   - `proxies.py`: branches, pads, mushrooms, decks, bridges, hall, elevator and hulls → `proxies.json` plus `X_col.glb`.
   - `canopy_cap.py`: the leaf-top collider.
   - `island_flatcol.py`: the flat island slab.
   - `make_colliders.py -- name:tris:scale`: detailed pushed-out mesh colliders (root_arch, crown, hall).
8. **Page:** `make_mml.py` → `nightglyders2.html`.
   - Built from the v1 core (`nightglyders_src.html`), plus `header2.txt`, plus `world2.js`.
   - `VER` is the cache buster, currently `?v=7`. Bump it every upload.
9. **Pack:** `pack2.py` → `out2/`.
   - Visuals: `gltfpack -c`, then gzip.
   - Colliders: `-noq`, a see-through material, plus a pink `_colv` copy for the `pads` debug command.
10. **Tests:**
    - `cd test && node run_test2.js`: 23 page checks; all pass.
    - `bvenv python scripts/sim.py`: the bot simulator (section 6).
    - Use `BOTSONLY=1` for a fast bots-only run.

## 4. Layout (`city.py`), the important numbers

**The tree:** everything is centred at (0,0); MML y is up; the island top is at y=0.

**Trunk stack (visual files are the cut `_d` versions):**

| Piece | y | Size (width / height) | Turn |
|---|---|---|---|
| `trunk_base_d` | -6 | 130 / 70 | 0 |
| `trunk_mid_d` | 72 | 148 / 74 | 25 |
| `crown_fork_d` | 200 | 124 / 82 | 0 |

**Floors:**
- Deck heights `D = [0, 79.8, 159.5, 239.3]`; the crown floor (`CROWN_FLOOR`) is 239.3.
- Decks sit in the middle of where the route branches arrive and leave:
  - deck 1 at about 203°, the **Hearth** deck;
  - deck 2 at about 325.3°, the **Village** deck (pods, beds).
- Each deck has a doorway into the hollow trunk.
- The front gate is at 77.5°, half-width 9 m, 18 m high.

**Elevator:**
- It runs up a shaft in the hollow trunk.
- Stops: cave -110, Root Hall 0.4, Hearth 79.8, Village 159.5.
- Rope bridges run from the pod to each doorway.

**Glide routes** (the important part): 3 routes. Each one goes:
1. up-branch out from a deck,
2. a hop onto a small lily pad (`glow_pad`, scale 4.5),
3. a hop onto a down-branch,
4. along it to the next deck.

- Solved by the pair solver in `city.py` so every gap is jumpable: jump about 1.6 m up and about 6 m/s run.
- The last branch, `limb_long_c` (cut by a vertical plane in `limb_cut.py`), enters the crown through a **crown gate**: a notch in the crown rim, `crown_gate` in `city.json`, with the floor edge at radius 60.5.
- Bots follow each branch's middle line (`path_up` / `path_dn` in `city.json`).

**Decoration branches:**
- 18 boughs: crown boughs, two low front boughs, village boughs.
- The branch roll is kept within ±8° so each branch's flat top stays on top.

**Leaf clusters:** `canopy_cluster` sits at bough tips and 78% of the way along. There is a filler ring on the roof, and chandeliers hang in the cave.

**Cave:** lily floor at -110, giant mushrooms, cave wall, and the Roost Rush arena at -85.

## 5. How "solid" works (Spire-style)

**The critical Otherside rule:** a collider must **never** have `visible="false"`, or Otherside never loads it and nothing is solid. Instead, colliders carry a fully see-through material: alpha BLEND, colour [0,0,0,0].

**How it is split:**
- The visible Meshy models have **no** collision.
- Clean, purpose-built invisible shapes do the work.

| Thing | Solid shape |
|---|---|
| Branch | Flat-topped tube along its measured top (`proxies.json` "limb") |
| Lily pad | Disk |
| Mushroom | Cap + stalk |
| Deck | Floor + rails |
| Bridge | Planks + rails |
| Elevator | Floor + waist-high wall + gate |
| Small props | Convex hulls |
| Leaf cluster | Height-field "leaf top" 1.6 m thick that follows the leaves from above. Tendrils under it are soft on purpose. |
| Trunk | One world-space `trunk_col`: an outer bark shell and an inner hollow wall measured per 3.75° × 1.25 m cell (99th-percentile radius, never inside a bark knob), the doorway tunnels, the crown bowl floor and the crown mesh above the floor |
| Island | One flat slab at y=0 with the shaft hole |

**Doorway edges:** door holes in the shell are filled back in with bark-following wedges, so there is no slot beside a door.

**The `pads` host command** swaps the colliders to pink see-through copies, so they can be checked in game.

## 6. The bot tester (`scripts/sim.py`)

It rebuilds the visible and solid scenes from the page's data and runs these checks:

| Check | What it does |
|---|---|
| Floor | Visible surface vs solid floor from above, every 3 m |
| Wall | Walks into visible things at body height |
| Z-fighting | Looks for surfaces that flicker against each other |
| **15 bots** | Island edge → gate → Root Hall → elevator; Root Hall loop; all 4 elevator stops; pod → bridge → doorway → each deck and around it; crown and lodge; cave → ramp → Roost Rush pads; **all 3 glide routes end to end**; **stand on every branch and walk each one trunk → tip** (24/24); **jump onto every risen Roost Rush perch** (16/16) |

**Last full run (v7):**
- All 15 bots pass.
- Floor: 891 of 38,909 spots sink, mostly the lumpy leaf tops and the island's outer cliff.
- Walls: 102 of 646 sideways hits are walk-through, mostly small bark knobs and grooves on the trunk and the lodge.
- Z-fighting: 10 spots.

## 7. What was fixed in this session (v5 → v7)

**Branches and routes:**
- Decks and doorways moved to the middle between the arriving and departing branches.
- The crown gate was added so the last branch walks into the crown with no hump.
- Lily pads made smaller so they don't sit on top of the branches.
- The branch roll limited.

**Trunk visuals:**
- Doorways recut cleanly; stray cutter walls removed. A floating flat wall in front of a door and a pale box above the crown came from these stray faces.

**Trunk collider:**
- Measured from the *uncut* trunk, so the layout is stable.
- The skin hugs the bark better.

**Leaves:**
- Leaf solids are now a "leaf top" instead of a big convex hull that blocked the branches.
- The middle leaf clusters moved further out along each bough.

**Textures (the user's polish request):**
- Most models now use **Meshy's own full-res textures** (atlas mode), with much higher polygon budgets.
  - Over-shrinking turned the leaves and tendrils into "floating shards"; that is fixed.
  - The leaf cluster is now 45k triangles with a 4096 texture.
- The giant trunk pieces, lily floor and cave wall use **hybrid** mode.
- Side-by-side renders against the Meshy pictures matched.
- **Warning:** the `polish_raw.py` "remove floating pieces" pass also removed real parts (the hammock's lantern, the flower bells). It was undone for those; don't use it blindly.

**Size:** the packed download grew to about 125 MB because of the 4096 textures.

## 7b. What was done in v8 (our own floors and walls, then a polish pass)

**Built** (scripts `src/scripts/own_*.py`, models `own_*`): decks (`own_deck1/2`), doorway tunnels (`own_tunnel1/2`, `own_tunnel_gate`),
the inside of the trunk + Root Hall floor + crown bowl floor (`own_hollow`), rope bridges (`own_bridge1/2`, `own_bridge_ramp`),
elevator floor (`own_pod_floor` inside Meshy `elevator_pod_e`), lily pads and Roost Rush perches (`own_pad`, `own_perch` + `_lit`),
island + cliff (`own_island`), cave floor + walls (`own_cave`). Each solid shape is made from the same geometry as the visual.
The Meshy trunk visuals are cleaned copies (`trunk_base_e`, `trunk_mid_e`, `crown_fork_e`, `own_trunk_clean.py`); the trunk collider is `own_trunk_col` (`own_trunkcol.py`).

**Build order for our pieces:** `own_tex.py` → `own_hollow.py profile` (measures, then runs `knots`) → `own_trunk_clean.py` → `city.py` →
`own_hollow.py build` → `own_tunnel.py` → `own_deck.py` → `own_small.py` → `own_island.py` → `own_trunkcol.py` → `make_mml.py` → `own_pack.py`.
`own_render.py out.png "cam" "look" lens radius samples WxH` renders any view; with `DIAG="x,y;x,y"` it names what each pixel hits instead.

**Polish fixes found by rendering:**
- *Floating magenta shards inside the trunk.* Three causes, all fixed: (1) Meshy trunk triangles crossing or hugging our hollow wall —
  `own_trunk_clean.py` now drops any face with a corner within 0.3 m in front of the wall (the outer bark is ≥ 2.5 m behind the wall, checked: no outer holes);
  (2) flat Meshy crown bits lying on the crown floor (clean band raised to 0.8 m above the floor inside r 60.1);
  (3) branch roots poking through the wall. Decoration boughs: `city.py unpoke()` slides each one out along its own line until its root is
  behind the wall (leafy crown boughs are also shortened so the tip and leaves stay put; bare village boughs keep their length).
  The one route branch that poked in (route 2's arriving branch, 7 m) is NOT moved (the jumps are solved): `own_hollow.py knots` bulges the
  wall smoothly round it (a bark knot, y 132–168, az 223–298, up to 9.4 m). `own_hollow_profile_base.json` = measured wall, `own_hollow_profile.json` = with knots.
- *Repeating glow grids.* The hollow wall used the bark's 9 m glow tile → now `bark_hollow` (plain bark colour `own_barkp_c` + big sparse vein map
  `own_vein_e`, 30 m tile on UV set 2). Cave walls and island cliff → `rock_v` (`own_cvein_e`, 4096 px = 120 m tile on a seamless cylindrical UV 2).
  Tunnel linings → `bark_plain` (no glow; the tunnels have their own cyan strips).
- One village bough was squeezed under the village route branch and deck: its start direction moved 260° → 200° (`city.py`, the 148 m bough).

**Last full run (v8):** 15/15 bots, 24/24 branches, 12/12 perches. Floor: 698 sink spots (none on our floors; leaves, branches, lodge).
Walls: 91 walk-throughs (none on our walls; trunk exterior knobs, lodge, branches). Z-fighting: 1 (inside one Meshy branch). Packed total 111 MB (was 125);
players download 34 MB of new files. Old Meshy floor/wall files (deck_crescent, lily_floor, cave_wall, ng_island_*, glow_pad, roost_perch, vine_bridge, *_d)
are still in the repo so v7 keeps working; v8 does not load them.

## 7c. v9 - what the user found in Otherside, and what it taught us (READ FIRST)

**The big lesson: Otherside only stops you on the FRONT of a collider triangle, and an open (paper-thin) sheet lets you sink in and
drop through when you land.** v8's floors/walls were open sheets with mixed facing: you fell through the island, got stuck in the
tunnel floors, ended up INSIDE branches and met invisible walls. v8's bot tester counted BOTH sides of every triangle, so it passed
all of that.  Everything that worked in game (lily pads, perches, hull props) was a CLOSED solid.

**Rules now (enforced by sim.py):**
- every collider is a CLOSED, outward-facing solid (sim.py fails any that isn't; the 3 Meshy bark solids are reported only -
  their source is too messy to close fully, and the closed dark-bark lining `own_trunk_back` behind them is the real stop);
- sim.py's collider scenes are ONE-SIDED (a back face is passed straight through), like the game;
- colliders are made FROM WHAT YOU SEE: `scripts/own_solid.py` (visual -> simplified -> each part one facing -> open sheets get
  real thickness pushed back from the player side, never more than 45 % to the model's own opposite side -> closed + checked).
  Options: `--voxel` (Meshy models: a watertight voxel skin first), `--hf` heightfield blocks (hearth bowl, hammock),
  `--cut` (drop the hearth's flames so you can jump into the bowl), `--hf-split` (cot posts solid to the floor).
  DO NOT skip glow materials: our glow inlays are cut INTO the floors (skipping them punched holes).
- `scripts/own_cols.sh` rebuilds every collider - run it LAST (own_small / own_deck / own_tunnel ... still write old open-sheet _col).
- `scripts/own_rays.py vis col` = player-side ray test of one collider vs its visual; `tmp/holemap.py`-style checks for floors.

**Branches:** the old proxies.json "limb" rows were the MIDDLE of the branch's width, but this Meshy branch is lopsided (its crest
wanders up to 13 m sideways and grows a 7 m lobe) - the routes ran along the flank.  `scripts/own_crest.py` traces the real
walking line along the crest (dynamic programming over the top surface of limb_long_col) -> proxies "limb" (old rows kept as
"limb_v8").  city.py re-solved the routes; `meshy/route_tune.json` (+ `own_fit_route.py`) tunes the start direction / spacings
so the decks, doorways and crown notch stay EXACTLY where the trunk is cut (202.86 / 325.26 / 29.47 deg - the raw trunk files
needed to recut doorways are gone).  The crown-gate branch's solid is the limb solid cut by limb_cut's plane (`own_cutcol.py`;
limb_cut's own loader skips the file transform and reads a length of 0 - use 1.9048).  Routes 2 and 3 need 3 short hops each
over bark knobs (the bots report them).

**Other v9 changes:**
- Trunk holes: `own_backing.py` = a solid dark-bark lining 1 m inside the shallowest bark (openings at the 3 doors).
- Elevator = the Spire lift, ported: invisible 1.2 m box floor + 16 wall pieces in the pod group that only moves up/down (only the
  visible shell turns); the 3 wall pieces facing a floor's bridge drop when the doors open; invisible click boxes over the floor
  names and the call lanterns; Spire's request / pump / self-heal / resync.  (world2.js has two helpers, `pad` and `hitBox` -
  invisible m-cubes, the only primitives; make_mml asserts nothing visible is a primitive.)
- Branch sound: ONE ring when a dark branch lights, never again while lit, max one per player every 4 s.
- Roost Rush: the 4 diagonal lily pads are CREW PADS in crew colours (own_pad_red/teal/mustard/cream, own glow textures); pads sit
  at staggered heights (0 / +6 / +12 cm) so overlaps don't flicker.  Gate tunnel floor 5 cm over the Root Hall floor.
- Riding moths: `own_mothpaths.py` -> meshy/moth_rides.json: 5 circles (2 moths each) that stay >= 1.2 m clear of every solid and
  pass within jumping reach of 5 bare branch tips; motion = x and z sine swings (an exact circle, nothing spins), flat invisible
  6 x 6 m back; only the visible moth turns/flaps.
- gzip with mtime=0 (unchanged files stay byte-identical).

**Last full run (v9, one-sided):** 15/15 bots, 24/24 branches, 12/12 perches; every collider closed; floor sinks 566 (553 on the soft
leaf tops, none on our floors); walk-throughs 39; flicker 1.  Pack 118 MB, 42 MB new to download.

## 8. Known issues and loose ends

- **Trunk skin vs bark:** a few spots on the trunk and the lodge can be walked into. The trunk skin is about 1.5 m outside the bark on average in grooves, which is an invisible gap in places.
- **Leaf tops:** about 2% of the leaf tops let you sink in slightly.
- **Crown boughs:** they rise into the leaf roof. You walk 25 m or more out, then hop or glide onto the leaves.
- **Island:** fixed in v8 — the cliff is solid rock now.
- **Branch texture:** the 140 m branches use a single 4096 atlas, so they are a bit soft up close.
- **Size:** 111 MB in v8. You could still drop the `_lit` duplicate textures or use KTX2.
- **Island bump:** one big Meshy `glow_flora` (scale 8.2, at -259,138) has a solid hull wider than the flower: 52 small invisible bumps beside it.
- **The knot** in the hollow (section 7b) is large; if the user dislikes it, the alternative is a trimmed copy of `limb_long` for that one branch (~+14 MB).
- **`world2.js` lighting swap:** it hides the base model when the lit copy shows, to avoid flicker. Keep that behaviour.
- **Remote:** unchanged since v4.
  - PIN 4593.
  - The host types "<PIN> <cmd>" into m-prompt `ng-host`.
  - Commands: play/start/stop/end/again/rematch/teams/rounds/music/show/lite/refresh/lift/pads.

## 9. Our own floors and walls — DONE in v8 (the original plan, kept for reference; see 7b for what was built)

**The user's words:** "change all our floors on this build and all our walls so they aren't meshy models but our own models that look and feel better… we should be using [Meshy] strictly as decoration and hero pieces."

**The user's choice (2026-11-29): floors + walls only.**
- **Replace with our own models:** the island ground, decks, bridges, lily pads, perches, the cave floor and walls, the inside of the trunk, the doorway tunnels, the elevator floor and the Root Hall floor.
- **Keep Meshy for:** the outside of the trunk, the crown, the branches, the leaves, the pods and all props.

### Ground rules for every new piece
1. **What you see is what you stand on.** Build each piece as one clean mesh, and make its solid shape from the same geometry: either the visual itself, or a simplified copy within ±5 cm.
   - This removes the Meshy-visual-over-invisible-shape mismatch, which is the cause of most sink, bump and walk-through reports.
   - Colliders still follow the Otherside rule: a see-through material, never `visible="false"`.
2. **Hand-made in Python/Blender (`bpy`/`bmesh`), procedural and repeatable.** Add one script per piece family, e.g. `scripts/own_floors.py`, writing `meshy/v3/own_*.glb` plus `own_*_col.glb`.
3. **No stretching.** UVs at world scale (1 UV unit = a fixed number of metres), with planar UVs on tops and edge/strip UVs on sides and rims. Use bevelled edges (2–3 segments) and smooth normals on curves, flat normals on flat tops.
4. **Look.** Use the textures in `tex/`, with normal maps for relief:

   | Texture | Where it goes |
   |---|---|
   | `ng_bark_*` | Wood and bark |
   | `ng_rings_*` | Wood planks and end grain |
   | `ng_moss_*` | Ground |
   | `ng_rock_*` | Cave and stone |
   | `ng_glow_cyan`, `ng_glow_violet`, `ng_glow_gold` | Inlays and trims |

   - **Colours:** deep navy and purple wood, with thin cyan or violet glowing inlay lines (emissive strips as separate small meshes or an emissive map). This matches the Meshy hero pieces.
   - Keep the polygon counts modest: a deck about 3–6k triangles, the island about 30–60k.
5. **Keep every number the layout uses** (deck heights, radii, door positions, pad tops, perch heights). Then `city.py`, `trunk_proxy.py`, `sim.py` and `world2.js` keep working with only name swaps.

### Pieces to build (in this order)
1. **Decks** (`own_deck`). Replaces `deck_crescent`.
   - Shape: a crescent plank floor hugging the trunk.
     - Same footprint as today: inner edge buried 14 m into the bark, outer edge about 108 m from the centre; deck 1 at 79.8 / about 203°, deck 2 at 159.5 / about 325°.
     - Radial planks with small gaps (visual only; the top stays flat).
   - Edges: a bark-wood rim beam, and waist-high railings with posts every 4 m.
     - Leave gaps in the railing where the route branches leave (about ±59° from the deck's centre) and where the bridge and doorway meet.
   - Underside: a few support struts going back into the trunk.
   - Glow: a cyan inlay along the outer rim.
   - Solid shape: the same floor plus the rails.
   - Check the beds, hearths, hall and critters that sit on the decks (`city.py` places them relative to `DECK_AZ`).
2. **Doorway tunnels** (`own_tunnel`). Clean arched bark tunnels through the trunk at each deck door, the front gate (77.5°, 9 m half-width, 18 m tall) and the crown gate notch.
   - Use the same width and height as the tunnel boxes in `trunk_proxy.py` (half-width 5, height 12 for deck doors).
   - Add a carved arch frame at both ends that covers the cut edge of the Meshy trunk.
   - The tunnel visual replaces the cut faces; the `doorframe` root_arch can go.
   - Solid shape: the tunnel's own walls, floor and ceiling. Replace the boxes and the refill wedges in `trunk_proxy.py`.
3. **Inside of the trunk** (`own_hollow`). A smooth hollow wall following `trunk_profile.json` "inner", from the Root Hall up to the crown floor. Use the 96 sectors, but smoothed and rendered as a proper surface with bark texture and glow vines.
   - Make the Meshy trunk's own inner surface invisible behind it, or push our wall slightly inward so it always wins.
   - Solid shape: the same surface, replacing the inner shell in `trunk_col`.
   - Add the Root Hall floor (a flat round plank or stone floor at y 0.4) and the **crown bowl floor**: a flat round floor at 239.3, radius 60.5, with a stone or plank pattern and a glowing ring.
4. **Rope bridges** (`own_bridge`). Planks on two rope or vine rails with posts, from the elevator pod's floor edge (r = POD_S·0.67) into the doorway tunnel.
   - Lengths come from `city.py` `bridge()`.
   - Solid shape: the planks plus waist-high rails.
5. **Elevator floor and Root Hall floor.** Clean disks with an inlay ring, at the existing heights.
   - Keep the Meshy `elevator_pod` as the visual shell, but give it our floor.
   - The elevator floor disk must keep radius 0.67·POD_S (no gap to the bridge).
6. **Lily pads and Roost Rush pads/perches.**
   - **Lily pads** (`own_pad`): a flat-topped glowing disk with a scalloped rim and a short stem. The top is exactly the walking surface. Same top height and radius rules as `glow_pad` scale 4.5 (radius about 4.1 m).
   - **Perch tops** (`own_perch_top`): flat-topped. Keep the Meshy mushroom stalk underneath as decoration if wanted, but the cap the player stands on is ours.
   - Both need `_lit` glowing versions for the touch lighting in `world2.js`. Swap visibility (hide base, show lit); don't overlap the two.
7. **Island ground** (`own_island`). Replaces `ng_island_out` / `ng_island_in` and Meshy `forest_floor`.
   - Shape: a flat walkable top at y = 0 with the same outline as `island_flatcol.py`.
   - Rim: a sculpted rocky rim and cliff going down to the underside.
     - Generated: noise-displaced rock strata with a rock texture.
     - A solid cliff, so falling off the edge slides down the rock instead of into nothing.
   - Shaft hole: the hole at the centre (radius 3.6) for the elevator.
   - Top surface: moss with gentle colour variation and glow-moss patches (emissive decals or a vertex-colour mask), all strictly flat.
   - Solid shape: the same top surface plus the rim and cliff.
8. **Cave floor and walls** (`own_cave_floor`, `own_cave_wall`). Replaces `lily_floor` (floor at -110, scale 95) and `cave_wall`.
   - Floor: a flat stone or root floor.
   - Wall: a smooth dome or cylinder rock wall with strata and glow crystals or veins.
   - Ramp: keep the ramp to the arena (CF -85, centre (0, 55)).
   - Keep the `giant_shroom` caps as decoration only, or give them our own flat caps if they are walked on.

### Code changes
- **`city.py`:** put the new names in place of `deck_crescent`, `vine_bridge`, `glow_pad`, `lily_floor`, `cave_wall` and the island pieces. Remove `doorframe` root arches. Add tunnel and floor placements.
- **`trunk_proxy.py`:** use the new tunnel and hollow meshes instead of the boxes and wedges. Keep the outer bark shell (the Meshy trunk exterior stays).
- **`make_mml.py`:** add the new names to the pack list and the `_col` auto-pickup. Bump `VER`.
- **`world2.js`:** pad and perch lighting names.
- **`sim.py`:** no logic change. The tags change, so update the expected tag names in the bots (`deck_crescent`, `glow_pad`, etc.).
- **`test/run_test2.js`:** update the model-name checks.
- **`island_build.py`, `island_post.py`, `island_cols.py`, `hgrid.py`:** replaced by the new island script. `hgrid.json` must be regenerated from the new island (it is used for placing flora, lanterns and critters on the ground).

### Testing and finishing
1. Run `sim.py` in full until all 15 bots pass. Targets:
   - floor sink spots on the new floors: 0;
   - walk-throughs on the new walls: 0;
   - z-fighting: 0 where our floors meet Meshy pieces. Raise ours 2–3 cm, or sink the Meshy part.
2. Render: the hero view, a deck close-up, a doorway close-up, the crown floor, the island edge and the cave. Look closely for seams, stretching and bits poking through.
3. Pack (`pack2.py`). Check the total size (it is 125 MB now; the new floors should *reduce* it, since they use small tiling textures).
4. Run the page test, push to GitHub, and send the user `nightglyders.html` plus previews, with a plain explanation of what changed.

### Rough effort
- About 1 day of agent work.
- Biggest risk: the island and cave (organic shapes) and getting the hollow wall to look good next to the Meshy exterior. Do the decks and tunnels first, since they are the most visible improvement.

### 7d. v9.1 - the lily pads pick your crew themselves
- In-game, standing on the crew pads did nothing. Picking relied only on the position probe, so the pads now count a touch
  (collisionstart/collisionend on each pad collider, the same way the roosts already work).
- Touching any pad while nothing is running opens the crews by itself (no `play` needed). A coloured pad sets that crew,
  plays a chime, and shows the crew moth plus the crew word over your head. `start` counts anyone who touched a pad in the last 20 s.
- No model changed, so VER stays ?v=9 and nothing is re-downloaded.

### 7e. v10 - crew pads that detect you, lift call pads, panel order
- Crew pads: each lily pad now carries three invisible JOIN BOXES 8 cm proud of its top (the Spire team-slab method), listening to
  collisionstart AND collisionmove (fires every 90 ms while you stand there). Standing on one opens the crews if nothing is running,
  picks that pad's crew, chimes and shows your crew moth + word. The boxes leave with the colliders when the floor drops.
- Lift: a CALL PAD at every landing, 8 m out from the shaft on the floor (small glowing lily pad + floating "Call the Lift" sign,
  wd_call). Step on it (invisible box, same method) or click the sign and the pod comes. Ignored while the pod is already open there.
- The panel inside the pod now reads bottom-to-top like the tree: The Hollow at the bottom, Glyder Village on top.
- Only new file: wd_call.glb.gz (VER stays ?v=9).

---------------------------------------------------------------------------------------------------------------------------------
## 8. HANDOFF FOR THE NEXT AI (written 2026-12-08, end of v10.1) - READ THIS WHOLE SECTION FIRST

The previous AI ran out of credits mid-task. Everything below is the complete to-do list, in the user's own words where possible, with
status. Work through section 8.2 item by item. The user (Dinopawnz) tests in Otherside and sends screenshots; he wants PLAIN,
non-technical explanations, the simplest steps, and files sent as chat attachments (nightglyders.html + preview pictures).

### 8.0 Standing rules (never break these)
- No primitives you can SEE. Every visual is a GLB model (Meshy hero pieces or our own Blender-built `own_*` models). Invisible
  m-cube collision boxes (`pad()` helper, visible="false") and invisible click boxes (`hitBox()`, opacity 0) are allowed - the
  Spire does the same. `make_mml.py` asserts only these two helpers create m-cubes.
- Every collider must be a CLOSED, outward-facing solid (Otherside collision is one-sided; open sheets let you sink/fall through).
  Build them with `scripts/own_solid.py` (see `scripts/own_cols.sh`, run it LAST) or write closed prisms directly (`own_lib.slab`).
- Meshy: the key is ONLY ever passed as the env var MESHY_KEY, never written to a file. ASK THE USER BEFORE SPENDING ANY CREDITS.
- User preferences (from his memory): visuals are top priority (WOW at first sight, "stunning, beautiful GLB models");
  MML builds face the arrival point (front toward where players spawn); merge static props; meshopt+gzip; no hidden objects.
- Elevator must behave like the Spire's (`spire_v3.html`, uploaded by the user earlier; world2.js has the port).
- Host code is 4593 (HOST_CODE in nightglyders_src.html). The remote (`nightglyders_remote.html`) types it automatically.

### 8.1 What exists now (v10.1, pushed)
- v9 (see 7c): closed colliders everywhere, Spire elevator, walking line on branches, crew pads, riding moths, one ring per branch.
- v10 (see 7e): crew lily pads detect players with invisible JOIN BOXES (collisionstart+collisionmove+collisionend); stepping on a
  pad opens crews by itself; "Call the Lift" pad + floating sign at every landing (8 m out from the shaft; step on it or click the
  words); lift panel ordered Hollow (bottom) ... Glyder Village (top). New file: wd_call.glb.gz.
- v10.1 (this commit), all in `src/scripts/world2.js`:
  - ROOST RUSH IS NOW MUSICAL CHAIRS. Before, anyone touching any lit roost was safe and Otherside avatars pass through each other,
    so with gliding almost nobody ever got knocked out - the game was not really winnable/fun. Now each round there are
    SEATS = floor(players x 0.75) (always at least one fewer than the players still up; alone: 1 seat). Seats are split over
    K = ceil(seats/4) lit roosts. Each lit roost has an invisible touch box on its cap; the first players to land take its seats;
    a full roost goes DARK (model swaps own_perch_lit -> own_perch). Hopping on the spot keeps your seat (1.5 s grace). At the drop
    only seated players are safe. The board shows the number of seats.
  - SOLO / ONE-CREW play: the game no longer "wins" instantly after round 1. With one crew (or one player) it keeps going until
    everyone misses a roost or the max rounds; the find window shrinks 5.2 s -> 3.2 s over the rounds (score = rounds survived).
    With 2+ crews it ends when one crew is left.
  - START from the controller is ONE PRESS: if nothing is running it opens crews, waits 1.6 s, counts everyone standing on the
    coloured pads (players standing still on a pad count too: `p.padAt`), and starts. The remote's START/OPEN CREWS hints updated.
    (The user said: "i dont want to type a number into a mushroom to start a game. just let me do it from the controller." The
    remote already had START; it types "4593 start" into the hidden prompt for you. Tell him: just press START on the remote.)
  - Page test `src/test/run_test2_v10.js`: 40+ checks pass incl. pad picking with no position data, seats (8 up -> 2 roosts,
    5 pile on one -> only 3 seated, roost goes dark -> "4 SAFE, 4 OUT"), solo run, call pads, panel order.
  - NOT yet tried in Otherside: v10 pads/call pads, v10.1 seats. Ask the user to test them.

### 8.2 THE FULL TO-DO LIST (everything the user asked for; status in brackets)
From the v8 feedback (all done in v9/v10 - just keep them working; re-verify in Otherside screenshots):
 1. [done v9] Jump into the hearth bowl and onto the hammock cots.
 2. [done v9] First-floor (Root Hall) floor solid - no getting stuck / falling through; no z-fighting at the treehouse entrance.
 3. [done v9] Can't jump inside objects (all solids closed).
 4. [done v9] Lit branches: stand ON them, not inside; solid to walk on.
 5. [done v9] Holes in the outside of the tree (seeing inside) - closed with own_trunk_back lining.
 6. [done v9] Elevator copied from the Spire (no button spamming).
 7. [done v10] Roost Rush: how to start, team lily pads visible, pads actually detect players (v10 join boxes).
 8. [done v9] Cave pads z-fighting (pads at different heights).
 9. [done v9] Only ONE beautiful ring per branch, not 100.
10. [done v9] Branches match what you see (no invisible walls; not longer than they look).
11. [done v9] Ride the butterflies/moths: they come near branches; flat invisible back pad you can stand on.
New in this session:
12. [done v10] "fix the game so the pads actually detect players".
13. [done v10] "a way to call the elevator if youre on a different floor than the elevator" -> call pads + signs on every landing.
14. [done v10] "the elevator, the floors are backwards. glyder village should be on the top and the hollow should be on the bottom".
15. [done v10.1] Start Roost Rush from the controller, no typing a code into the mushroom.
16. [done v10.1, verify in-game] "is the game fun? did you check if its actually winnable by 1 player since everyone has the
    ability to glide?" -> seats/musical chairs + solo mode (see 8.1). Consider also: tune SEATS ratio (0.75), FIND_MS, GLYDE_MS
    after the user plays it; maybe a short "how to play" sign at the arena (GLB word models, see scripts/words3.py).
17. [NOT DONE - IN DESIGN] THE CLIMB: "the center of the tree where we call the lift needs to have branches or rather ledges
    around the interior of the trunk going all the way up so nightglyders can jump all the way up to the top of the tree and glyde
    their way up ... we dont want it to be just an easy climb the stairs sort of thing ... a little challenging and fun ... not too
    challenging ... players can glyde so just challenge their minds a little but make it so they can climb from floor to floor
    without using the lift."  -> design + measurements in 8.3.
18. [NOT DONE] TOP OF THE TREE IS UNREACHABLE: "I noticed that the top floor of the build actually has no way to actually get to it.
    So there needs to be a way to arrive to that part of the tree." (The crown bowl / Glyder Lodge at y 239.28. In theory the last
    glide route branch reaches the crown gate at az 29.47 r 60.5, but the user says there is no way up - treat it as unreachable.)
    Solutions to build: the climb ending through a hatch in the crown floor (8.3), AND consider a 5th elevator stop "crown"
    (the shaft would have to pass the crown floor; the Lodge stands over the centre - check), and/or fix the outside route.
19. [NOT DONE] CAVE ACCESS WITHOUT THE ELEVATOR: "There also needs to be a way to arrive to the cave in the basement without
    requiring an elevator." The cave (The Hollow, Roost Rush) is at cave floor y -110, arena floor CF -85 (arena centre (0,55),
    r 27), lift stop az 90. Today ONLY the elevator reaches it. Ideas: a sinkhole/cave mouth on the island that you jump into and
    GLIDE down into the cave (on-theme), plus a way back up (rope ramp from the lily lake exists: own_bridge_ramp from
    [70,-110,-20] to [17.7,-85,37.3]); or a spiral tunnel/ramp from the Root Hall down. The elevator shaft itself is only ~3.4 m
    radius (no room for ledges).
20. [NOT DONE] A REAL TREEHOUSE AT THE TOP: "towards the top of the tree, we want there to be like an actual tree house like in this
    image" (reference: src/climb/treehouse_reference.jpg - a multi-storey warm wooden treehouse village in a giant tree:
    stacked houses with glowing windows, pagoda-like roofs, wraparound balconies with railings, many lanterns, rope bridges,
    purple banners, a big glowing purple "NightGlyders" sign with the logo, waterfalls/cliffs and a sunset sky around).
    "the top part of the tree has to have a beautiful tree house and maybe somehow needs to have a lighter theme than the rest of the
    build. Kind of like the top of the tree house is closer to the sun and so its a little brighter" and "there needs to be a way to
    see outwards and have a beautiful view of nightglyders gliding around and the butterflies and stuff like that".
    Notes: the current crown has great_hall ("Glyder Lodge", Meshy, scale 22, at r 6 az 90 y 228.1) on a stone bowl floor
    (own_hollow.py builds the floor, r 0-60.5, top 239.278, 1 m thick) inside crown_fork_e / canopy. Plan: a hero treehouse
    (ask before Meshy credits! or build it procedurally in Blender with own_lib: plank/wood materials exist) with walkable
    hand-made floors + closed colliders, open balconies/windows facing OUT over the glide routes and moth paths, warm golden palette
    (light wood, gold lanterns, warm emissive), a brighter "golden hour" sky dome visible only up there (use a zone group with
    visible-to, like ZONES.r / ZONES.c in world2.js), purple NightGlyders sign (wd_title exists). Keep triangle budget in mind
    (Spire memory: ~1M triangle limit overall). The view: make sure canopy_cluster leaves don't block the outward view.
21. [ongoing] Deliver: push to GitHub dinopawnz/nightglyders (branch main), send nightglyders.html + previews, plain explanation.

### 8.3 THE CLIMB - everything measured so far (tools in src/climb/)
Geometry of the hollow (surveyed with rays against the real colliders; raw data src/climb/survey.json.gz):
- The trunk interior is ONE huge open column from the Root Hall floor (top y 0.4) up to a dome ceiling. Nothing inside it except
  the elevator pod (radius 3.35 round the centre - keep everything at r > 5), the two rope bridges and a little wall decor.
- Wall radius W(az, y): use `wall(az, y)` from scripts/own_common.py (reads meshy/v3/own_hollow_profile.json - the smoothed wall
  own_hollow.glb is built from). Roughly: 35-39 m at y 0-50; 45-57 at 60-90 (bulge round the hearth doorway); 30-41 at 96-190
  (pinch: r 33-34 at y 184 for az 60-130); bulges to 45-69 at y 200-224 (crown fork); then a dome closes inward from y ~224 to the
  ceiling. Ceiling = underside of the crown floor at y 238.28 (flat for r < ~30 at az 60-150; elsewhere the dome is lower).
  Crown floor top = 239.278 (city.json crown_floor).
- Bridges (scripts/own_small.py `bridge()`): own_bridge1 at az 202.86, deck y 79.76, runs from r 3.37 to r1 = 57.64;
  own_bridge2 at az 325.26, deck y 159.52, r 3.37 -> r1 36.68. Half width 2.0; SOLID RAIL WALLS 1.15 m high on both sides
  the full length (so the climb must meet a bridge through a gap in the rail - add a side landing + rail gap in bridge(), rebuild
  with own_small.py then own_cols.sh). Doorway tunnels own_tunnel1/2 at the bridge ends, mouth half width ~5-6 m.
- Things on/near the wall: 11 big shelf_fungus decor (r ~46, y 100-190, scale 9-12, walkable colliders - could be rest stops);
  'village' limb_long boughs rooted at r 37-49, y 104-189; Root Hall floor: hearths r 18 (az 200, 330), hammock cots r 30 every 32
  deg from az 110, glow_flora r 32-36 every 30 deg, critters r 22-30; front gate tunnel at az ~77.5 (y 0-18). Call pads r 8.
- Lodge (great_hall) footprint at floor level: r <= ~19-23 for az 70-160 (its underside hangs into the hollow at r < 16, y 229-238).
- Jump model used everywhere (route solver city.py, sim.py): ~1.6 m jump height, ~6 m/s run. Planned limits: normal step rise
  0.75-1.15 m with edge gap 0.6-2.4 m; "hard" rise <= 1.25 or gap <= 3.0 (rise <= 0.9); glide leaps: drop 1-3 m over 4-6 m gaps
  (also doable as a plain running jump - glide only makes it easier); headroom: any two ledges that overlap in plan must be >= 3.0 m
  apart vertically (2.35 m body + ~0.65 ledge thickness); every jump corridor must be clear of other ledges.
- Design (agreed direction, not built): glowing shelf-fungus ledges (OUR OWN Blender mesh, ~200 tris each: moss/wood top, cyan
  glow rim band, wood_dk sides, two stacked lips underneath with glow_violet undersides so you see the spiral glowing above you;
  rest platforms violet rim, glide-leap take-off ledges gold rim) embedded >= 0.3 m into the wall, MERGED into one visual + one
  closed collider per segment (own_climb1/2/3 + _col, closed prisms via own_lib.slab), placed as statics in the trunk zone
  (ZONES.r) via make_mml.py like own_trunk_back.
  Segment 1: Root Hall floor -> side landing on the Hearth bridge (arrive on side A, walk across the bridge, leave from side B).
  Segment 2: Hearth bridge -> side landing on the Village bridge (same trick).
  Segment 3: Village bridge -> wall ledges up to the pinch at y ~183 near az 95 -> THE HEARTROOT: a hanging root column
  (radius ~1.3, bark) at (az 95, r 28.5) from y ~180 up through a round HATCH (radius ~3.4, concentric) in the crown floor,
  ending as a stump ~2 m above the crown floor next to the Lodge. Shelves spiral round it (90 deg per step, ~1.05 m rise,
  ~4.2 m per turn); the top 2-3 shelves sit inside the hatch's open ring so there is headroom; last step onto the floor (+0.5-1.3).
  Variety/"challenge the mind": rest platforms every ~13-18 m, a hanging-root spiral in segments 1 and 2 too (leap from the wall
  to a root, spiral up, leap back - roots hang from the dome, keep them away from bridge azimuths), glide leaps, a few deep/shallow
  alternating ledges, a few higher-precision jumps. AVOID switchbacks that go back over the path just climbed (they always break
  headroom at the turn - worked out in detail), and avoid long dead ends.
- Cutting the hatch: own_hollow.py `build` is deterministic (re-run gave an identical file), so change the crown-floor annuli there
  (cut a circle; shapely 2.2 is installed in bvenv - constrained_delaunay_triangles - floors use world-planar UVs) and add a collar
  + glowing rim. WARNING: own_hollow.py build ALSO overwrites own_hollow_col.glb with an old open sheet - afterwards re-run the
  own_hollow line of own_cols.sh (own_solid.py ... --tris 26000 --thick 1.5 --tmin 0.2) and ray-check the hole is open.
- Validation plan: plan-view headroom/corridor checks with shapely, then rays against the real COL/VIS scenes (import scripts/sim.py
  in bvenv: `from sim import COL, VIS, first_hit`; loading takes ~45 s), then bots: add the climb collider to sim.py and walk/jump
  every step with Bot.walk_to / Bot.jump_to; render previews with own_render.py (it now also draws the call pads + signs).

### 8.4 How to build / test / ship (working folder was /home/claude/ng = repo src/ + meshy/v3 models)
- If /home/claude/ng is gone: recreate it from src/ (scripts, test, data -> meshy/, tex, fonts, html) and unpack the .glb.gz
  models from the repo root into meshy/v3 (see sections 1-7). Tools: Blender-as-a-module python (`bvenv`, pip bpy) with pygltflib,
  numpy, shapely; gltfpack; node + jsdom (test).
- Page: `python3 scripts/make_mml.py` -> nightglyders2.html (core nightglyders_src.html + header2.txt + world2.js + data).
  VER stays "?v=9" unless an existing file name must bust caches; new files just get new names.
- Test: `node test/run_test2_v10.js` (needs out2/ for the "every model file is packed" check).
- Colliders: `bash scripts/own_cols.sh` (LAST, after any script that writes models). Sim bots: `bvenv/bin/python scripts/sim.py`
  (`quick`, or BOTSONLY=1).
- Pack: `python3 scripts/own_pack.py` -> out2/ (unchanged files are copied byte-identical so players keep their cache). Copy the
  changed out2 files + nightglyders2.html (as nightglyders.html) into the repo; commit; push; check a raw URL returns 200.
- New word signs: scripts/words3.py (Cinzel gold words) -> glb/ then copy to meshy/v3, add to `words` in make_mml.py.

---------------------------------------------------------------------------------------------------------------------------------
## 9. v11 (2026-12-08 night) - the treehouse, the climb, the updraft, the lift to the top

Items 17-20 of 8.2 are DONE (not yet tried in Otherside - ask the user to test). Working folder recreated from the repo: models were
unpacked with `gltf-transform` (decode meshopt, dequantize, bake node transforms) into meshy/v3. They are INTERLEAVED (byteStride
32/40): sim.py and own_updraft.py read strides now. own_pack.py copies a model byte for byte unless meshy/v3/X.glb is newer than
T0 (2026-12-08 20:40): change T0 next session (or re-unpack first).
- **Lift to the top**: 5th stop "crown" (y 239.28, door az 90). The old crown Lodge (great_hall) is gone (make_mml skips it).
  The crown floor is now its own model `own_crown` (own_crown.py: lift shaft r 3.6 + the climb's hatch at az 95 r 29, gold rings,
  hatch railing open toward the treehouse); own_hollow.py no longer builds it (CROWN_IN_HOLLOW=1 brings it back). The treehouse
  door (`own_th_door`) rises 4.3 m into the tower wall while the pod is there (world2.js `isDoor` gate). Word `wd_crown` "Treehouse".
- **Treehouse** `own_th2.py` (Blender python; the first try own_treehouse.py is superseded): a stacked pagoda village round the
  Heartwood (lift tower r 3.65-4.6), 4 tiers of houses each on the roof below (no stilts - the owner disliked empty space under it),
  flared shingle roofs with courses, hip ribs + hooks, dormers, verandas/balconies with railings, banners, vines, string lights,
  OUR OWN paper lanterns (owner: no reused lanterns, make new assets), stained glass on the atrium side, plaster + timber inside.
  The Sun Stair (helix r 4.6-8.0, 13.5 m a turn from az 110) climbs the atrium; at each tier the passage is a HALL (a real room:
  fireplace, beds, table + benches, bookshelf, rug, lanterns) from the stair to the balcony. Lookout +35.5 with a 2-tier pagoda +
  the NightGlyders sign (wd_title). Sky bridge az 70 to the GLYDE POINT (r 75, open rail gap to jump off) + `wd_glydept`.
  AO baked into COLOR_0 (own_lib.write_visual colors=). ~306k tris. Golden-hour sky `own_sky_gold` (S3 700, y 240) in zone "t"
  (players y>234 & r<100 only; unknown players do NOT see it). Zone "r" widened to r<72 (the climb).
- **The Climb** `own_climb.py plan|build` (needs sim's COL): 188 footholds - 5 stools from the Root Hall floor, wall shelves,
  violet rest shelves, landings joined to the Hearth / Village bridges (rail gaps: own_small.bridge(gaps=...)), 3 MOTH LIFTS
  (world2.js mothLift: waypoints there and back, 5.5 s stops), the HEARTROOT (root column through the hatch, shelves 90 deg apart).
  Every ledge checked against the real solids; tmp/bots11.py jumps all 182 gaps edge to edge: 0 fail. own_clipbark.py removed the
  Meshy bark collider lips that poked into the hollow (e.g. a 1.5 m invisible ledge at y 72, az 144-153).
- **The Updraft** `own_updraft.py`: sinkhole at (-28, 165) r 6.6 cut into own_island + own_cave (cut the ORIGINAL files once -
  re-running on an already cut file degrades it), `own_sinkhole` (lining, rolled lip + roots, catch ring at -80, landing joined
  to the arena's front pad), a moth: top -> catch ring -> arena landing and back. Sign `wd_updraft`.
- Tests: `node test/run_test2_v11.js` (45 PASS), `BOTSONLY=1 sim.py quick` 16/16, tmp/bots11.py (climb 0 fails, every treehouse
  hall, lookout -> sky bridge -> glyde point, updraft catch ring + landing).
- Not done / ideas: canopy clusters in front of the Glyde Point were NOT raised; wd_rest exists but is unused.

---------------------------------------------------------------------------------------------------------------------------------
## 10. HANDOFF FOR THE NEXT AI (written 2026-12-09 ~03:00, v11b) - READ SECTIONS 8.0, 9 AND THIS WHOLE SECTION FIRST

The previous AI ran out of credits. Everything is pushed to branch **`v11-treehouse`** (NOT main). The live game loads models from
`raw.githubusercontent.com/dinopawnz/nightglyders/main/`, so the user's live world is still v10.1. Test page that loads from the branch:
`nightglyders_v11test.html` (same as nightglyders.html, BASE -> /v11-treehouse/). The previous AI's attempt to push to main was blocked
by a safety check; ASK THE USER before pushing/merging to main ("push it to main" or he merges the branch on GitHub himself).
GitHub IS connected now (add_repo dinopawnz/nightglyders with access "push" worked).

### 10.1 What the user said this session (his words, keep honouring them)
- "the tree house needs to match the quality of the rest of the build and be beautiful, not primitive. needs to look AAA"
- "also looks a little weird with all that empty space under it" (-> no stilts; stacked houses)
- "use blender" (no Meshy credits for the treehouse)
- "is there stairs inside the treehouse to get up and down? ... make the inside nice as well"
- "dont reuse that lantern lit core. its everywhere already...come up with your own assets" (-> own paper lanterns, stained glass,
  panelled tower with gold sun medallions; NO seed_lantern / Meshy hearth / hammock in the treehouse)
- "can we use nicer fire for the fireplace? ... in my spire build or in my dippys princess castle" (-> done: castle fire, see 10.3)
- "i told you i dont want primitive items and yet i see a bunch inside the treehouse. make sure you used your best blender skills to
  detail everything inside the tree house nicely and make sure players are able to get around the tree house easily. make sure there
  is no zfighting anywhere and make sure nothing looks out of place"  <- THIS IS THE OPEN TASK (10.4)
He has NOT tested v11 in Otherside yet. He wants plain non-technical explanations, files as chat attachments + preview pictures.

### 10.2 Rebuilding the working folder (/home/claude/ng is gone in a new session)
1. Clone: `git clone --depth 1 -b v11-treehouse https://github.com/dinopawnz/nightglyders /home/claude/nightglyders` (after add_repo).
2. Make /home/claude/ng: scripts/ test/ = src/scripts, src/test; meshy/ = src/data/*.json; meshy/v3 = src/data/v3; tex/ texcache/ fonts/
   = src/tex, src/texcache, src/fonts; snd/ = the repo's *.mp3; `echo '{"RB_PTS":[[0,0],[1,0]],"RI_PTS":[[0,0],[1,0]]}' > ng/layout.json`
   (nglib/words need it).
3. Unpack every repo `*.glb.gz` into ng/meshy/v3/*.glb with src/tools/unpack.mjs (node + npm i @gltf-transform/core
   @gltf-transform/extensions @gltf-transform/functions meshoptimizer; `node unpack.mjs X.glb.gz out.glb`, run 8 in parallel).
   Unpacked visuals are INTERLEAVED (byteStride 32/40): any reader must honour byteStride (sim.py and own_updraft.py already do).
4. Tools: `python3.11 -m venv /home/claude/bvenv; bvenv/bin/pip install bpy pygltflib numpy shapely trimesh mapbox_earcut pillow`;
   `pip install --break-system-packages pygltflib numpy shapely trimesh mapbox_earcut`; `npm i -g gltfpack`; `cd ng && npm i` (jsdom).
5. own_pack.py: a model is re-packed only if meshy/v3/X.glb is newer than T0 or not in the repo. SET T0 to the time you finished
   unpacking (edit the T0 line in scripts/own_pack.py) or everything you unpacked gets re-packed (bigger downloads).
6. IMPORTANT ORDER for own_updraft.py: it CUTS the hole into own_island.glb / own_cave.glb. Run it only on UN-cut originals: the
   repo's own_island.glb.gz / own_cave.glb.gz on branch v11-treehouse are ALREADY CUT. Original uncut ones are on main. If you must
   re-run it: unpack own_island / own_cave from MAIN first. Then re-run own_solid for both (see 10.5).

### 10.3 What v11b added after section 9 (all on the branch)
- **Treehouse = scripts/own_th2.py** (bvenv). Halls (walk-through rooms) at every stair passage (T0 halls at az 90, 30, 215; T1-T3
  at the stair joins). Half-timbered plaster interiors, panelled tower with gold sun medallions, stained glass toward the atrium,
  paper lanterns (3 colours) everywhere instead of box lanterns, ground tier floors are real 8 cm decks (FT0) - veranda deck
  excludes the hall footprints, atrium deck ends at WALL_IN, hall floor = hall footprint (no overlapping planes).
- **Blender props = scripts/own_props.py** (bvenv; real bmesh modelling + bevel/subsurf/solidify, lathe-turned parts, draped quilt):
  own_th_bed, _table (bowl, fruit, mugs, candle), _bench, _shelf (books from a spine atlas, jars), _fireplace (individual
  bevelled stones, lintel, jambs, slab hearth, mantel on corbels, candles, vase, logs, embers), _chimney (1 m stone course, stacked
  to the ceiling), _pot (terracotta + leaf rosette + flowers), _flowerbox (window boxes), _rug (thick, fringed), _barrel,
  _cushion. Sizes -> meshy/v3/own_props.json. own_th2.py places them with prop(name, pos, inward) -> own_treehouse.json "props"
  [file,x,y,z,ry] + a closed box solid each; world2.js instances them in ZONES.t (only players up there get them).
- **Fire**: the castle's flame cards `citadel_fx_fire.glb` (from github dinopawnz/castle) + `fire_crackle.mp3` (12042 ms loop).
  own_treehouse.json "fires" [x,y,z,ry]; world2.js makes two crossed copies per fireplace with flickering sy/sx anims + loopSound.
- Updraft: sinkhole lip edge dips below the grass (-0.12), arena landing 14 cm below the lily pad (no coplanar overlap).
- Tests that pass on the branch: `node test/run_test2_v11.js` (no FAIL), test/bots11.py (climb 182 jumps 0 fail; stair to lookout;
  every hall -> balcony; lookout -> sky bridge -> glyde point; updraft catch ring + landing), test/bots11b.py (crown gate -> hall 30 ->
  atrium; hatch -> front hall -> lift door; back hall 215 -> atrium; atrium -> stair foot) - all PASS.
- Previews in src/climb/: th2_hero.png, hall4.png (ground hall with props + fire), props.png / props2.png (prop showcase).

### 10.4 STILL TO DO (in this order)
1. **Z-fighting in the treehouse** (the user explicitly asked "no zfighting anywhere"). test/zf.py (bvenv; dense rays round the
   treehouse/climb/sinkhole, split by material, ignores rays starting inside solids) found, at < 5 cm:
   - own_treehouse siding* + window  (~165 spots): win() puts the glass only 3 cm in front of the wall (`q = c + n * 0.03`) and the
     inner hall windows 5 cm in front of the plaster. FIX: move the glass to >= 6 cm proud (and the frame boxes to stay in front of it),
     or better recess it: glass 2 cm BEHIND a cut opening (needs holes in the wall grid) - simplest is +0.07 and frame at +0.1.
   - siding* + sunwood_dk / sunwood (~50): the plinth / top plate / belt beam boxes (bbox in house(): offsets n*0.06..0.09 with half
     depth 0.1-0.13 -> their back faces sit ON the wall) and the shutters; and door plank boxes (door(): n*0.06, half 0.05 -> back
     face 1 cm from the wall). FIX: give every trim piece its back face >= 3 cm INSIDE the wall (intersect, never touch) or >= 6 cm out.
   - sunwood + sunwood (17): overlapping beams / posts (e.g. hall corner posts vs house corner posts at the same spot).
   - own_island moss_top + own_sinkhole moss (10): the lip's second ring (HR+3.0, y 0.04) is ~3 cm over the grass -> lower it to
     -0.05 too or raise to +0.12.  own_th_rug + own_treehouse (6): the rug top is 2.4 cm above the floor -> lift_rug to +0.01 base and
     make the rug 3.5 cm thick, or keep and accept (it is a solid with sides).
   Re-run test/zf.py until "near-coplanar spots" is ~0 for own_treehouse/own_sinkhole. Also run `bvenv/bin/python scripts/sim.py
   quick` (its zfight_check + closed-solid gate + 16 bots).
2. **"No primitive items"**: things in own_th2.py that are still plain boxes/blobs and should become own_props.py models:
   window frames/sills/shutters (bbox -> a framed window prop with a carved sill and plank shutters), door leaves (5 bbox planks ->
   a door prop with iron straps + ring handle), the T3 window-seat boxes, the sign board (bbox), lantern bases, railing posts
   (box_geo -> turned balusters/posts from own_props.turned()), the pavilion/veranda posts (bbox -> carved posts with brackets),
   the old leaves() blobs (still used by tier_floor? check `grep -n "leaves(" own_th2.py`; replace with the pot/flowerbox props),
   the stools of the climb are fine. Keep triangle count sane: own_treehouse.glb ~273k tris + props (instanced) ~32k unique.
3. **Navigation polish** (user: "make sure players are able to get around the tree house easily"): bots pass, but add wayfinding:
   small carved arrow/word signs at the atrium ("Up to the Lookout", "Balcony", "Lift") - make new words with scripts/words4.py
   (Cinzel gold), place in ZONES.t; make sure no prop blocks a door (beds/table/barrel are along the side walls; check hall4.png);
   check the stair's railing gaps line up with each hall door (they do: ramp gaps +-15 deg at the joins).
4. **Re-render previews** (scripts/own_render.py; for props/fires make a temp city json with the "props"/"fires" from
   own_treehouse.json as items - see how /tmp/city_th.json was built in this session: items {'f':file,'t':[[x,y,z,0,ry,0,1,1,1]]};
   fire = two citadel_fx_fire items scale 0.95 ry 0 and 0.78 ry 90) and send them + nightglyders_v11test.html to the user.
5. Ask the user to test in Otherside: the lift to "Treehouse", the climb (starts at the glowing stools left of the Root Hall
   entrance, sign "The Climb"), the 3 riding moths, the hatch, the Updraft (sinkhole left of the lantern path), the halls, fire sound,
   Glyde Point. Then merge/push to main with his OK (copy out2/* + nightglyders.html (BASE main) to the repo root).
6. Nice-to-have from section 9: raise the canopy_cluster filler leaves in front of the Glyde Point if the view is blocked in game;
   "Rest" signs (wd_rest) at the climb's rest ledges.

### 10.5 Build order cheat-sheet (from /home/claude/ng)
  python3 scripts/own_suntex.py            (textures; also: own_suntex sunbark/rug/paper/stained/plaster/props_tex helpers)
  bvenv/bin/python scripts/own_props.py     -> own_th_* props + own_props.json   (BEFORE own_th2.py: it reads own_props.json)
  python3 scripts/own_crown.py              -> own_crown(+_col)
  bvenv/bin/python scripts/own_th2.py       -> own_treehouse(+_col), own_th_door, own_sky_gold, own_treehouse.json (~2 min, AO bake)
  bvenv/bin/python scripts/own_climb.py build   (needs the page built first: it loads sim's COL) -> own_climb, own_climb_top, _col, json
  python3 scripts/own_updraft.py            (ONLY on uncut island/cave, see 10.2.6) then:
  bvenv/bin/python scripts/own_solid.py -- meshy/v3/own_island.glb meshy/v3/own_island_col.glb --tris 20000 --thick 2.0 --tmin 0.3  (same for own_cave)
  bridges with rail gaps: see the inline script in section 9 / own_small.bridge(gaps=...) + own_solid --tris 8000 --thick 0.5 --tmin 0.05
  python3 scripts/make_mml.py -> nightglyders2.html ; python3 scripts/own_pack.py -> out2/ ; node test/run_test2_v11.js
  Deliver: copy out2/* + nightglyders2.html (as nightglyders.html) into the repo; commit; push (branch, or main with the user's OK).
  Commit messages end with: Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>

## 11. v11c (2026-12-12) - "no primitives, no z-fighting, easy to get around": DONE on branch v11-treehouse
The user came back with credits and said "just continue". This pass finished section 10.4 items 1-3. READ 8.0 + 10 too.

### 11.1 What changed (all on the branch, NOT on main yet - the live world is still v10.1)
- **New Blender kit `src/scripts/own_kit.py`** (bvenv): building parts modelled in Blender and BAKED INTO own_treehouse.glb
  (one draw call per material, nothing instanced): `window(w,h,kind,shutters,corbels)` (mitred moulded casing, reveal linings,
  glass 6.5 cm proud inside them, glazing-bar cross as one outline, sloped sill with nosing + drip groove, cornice, optional
  carved corbels and swung-open Z-braced plank shutters on iron pintles; kind ext | int (night-sky glass, stool + apron) |
  stained), `door(w,h)` (arched 5-plank door, iron strap hinges + rivets, ring handle, porthole, moulded arched surround,
  keystone, nosed threshold step), `leaf` (the halls' open front door), `casing` + `lining` (hall doorways, both faces),
  `baluster`, `newel` (railing post, moulded cap + ball finial), `column` (veranda posts: chamfered shaft, moulded base +
  capital + a carved ring), `bulb` (glass string-light lanterns), `seat` (panelled window seat), `signboard` (lookout sign),
  `porthole` (lift door).  `python own_kit.py` alone writes meshy/v3/own_kit_show.glb (every piece side by side) + tri counts.
  own_th2.py places them with `kit_add(geo, piece, centre, n_out, xax=None)` (x along the wall, y up, z out of the wall).
- **Glass textures** `own_suntex.py glass2` -> own_glass_c/e (warm lit room with tied-back curtains), own_glassn_c (night sky seen
  from inside).  Material names in own_kit.KIT_MATS: glass, glass_n, door_wood, iron, brass, bulb_glow, bulb_rose.
- **own_th2.py**: windows only on the walls you can see (front + atrium-side; the side walls between houses are hidden -> no
  windows/doors/trim there, that also removed doubled posts/beams); doors >= 1.62 m from windows; plinth / top plate / belt
  beams end INSIDE the corner posts, posts stop under the plate; turned balusters every ~0.46 m + newels (closed rings no longer
  get two posts on one spot); veranda posts = kit columns (bracket arms start 6 cm apart); string lights = glass bulbs on a thin
  iron wire; halls: wood wainscot (skirting, boards, CCW dado rail, stiles kept off the posts), timber posts never across a
  window, moulded casings + jamb linings at every doorway, the open front leaf has a collider; T3 window seats = kit seat;
  lookout sign = kit signboard; sky-bridge planks start/stop at the floor edges; lift door: studs + kit portholes.
  Visual 526,621 tris (was 273k); own_treehouse.glb.gz 4.0 MB (was 2.4).  Build ~2.5 min (AO bake).
- **Wayfinding** (user: "make sure players are able to get around the tree house easily"): words4.py --only-new makes
  wd_lookout "Up to the Lookout", wd_down "Down to the Lift", wd_balcony "Balcony", wd_lift "Lift".  own_th2 puts their
  [file,x,y,z,ry,scale] in own_treehouse.json "signs" -> make_mml D.THS -> world2.js places them in ZONES.t, gently bobbing:
  Lift over the lift door, Up to the Lookout over the stair foot (turned to face the lift door), Balcony over the stair-side
  door of the T1/T2/T3 halls, Down to the Lift at the stair head on the lookout.
- **own_lib.box_geo bug fixed**: with left-handed axes it built INSIDE-OUT boxes (winding against the normals).  Older built
  models were repaired in place with `src/scripts/fix_winding.py` (index buffers only): own_bridge1, own_bridge2,
  own_bridge_ramp (was inside-out on main too), own_climb, own_climb_top, own_tunnel_gate, own_tunnel2.
- **Root Hall flicker fixed**: own_hollow's stone collar round the lift shaft went 0.8 m below the ground, lying 1-3 mm in
  front of the island's shaft wall (seen when riding to the cave).  own_hollow.py now stops it at y 0.02; the current
  meshy/v3/own_hollow.glb was patched in place (145 vertices) - no rebuild needed.
- **Sinkhole lip** raised >= 11 cm over the grass (`own_updraft.py sinkonly` rebuilds ONLY the sinkhole; never re-cut the
  already-cut island/cave, see 10.2.6).  Its solid top is 0.14 now.

### 11.2 Checks (all run on the final build) - keep using them
- `node test/run_test2_v11.js`: no FAIL; new checks "treehouse wayfinding signs ... only up there" and "treehouse furniture (24)".
- `bvenv/bin/python scripts/sim.py quick`: closed solids PASS, 16/16 bots PASS, its z-fight scan 0 spots.
- `test/bots11.py`: climb 182 jumps 0 failed, stair -> lookout, every hall -> balcony, ground hall -> veranda, bridge -> Glyde Point,
  Updraft.  `test/bots11b.py`: all PASS, z-fight 0.
- **NEW `test/zf_exhaustive.py`** (bvenv): every triangle pair, not sampled; counts only overlaps a player can SEE (rays from the
  spot must mostly hit the front of something or escape - inside closed voids they hit wall backs).  Run:
  `bvenv/bin/python test/zf_exhaustive.py meshy/v3/own_treehouse.glb 0.001 --props meshy/v3/own_treehouse.json --occluders meshy/v3/own_crown.glb --dump`
  Result: 1 visible pair closer than 1 mm (a dormer cheek, 0.7 mm) - was 862 before this pass.  Otherside is Unreal 5
  (reversed float depth): real flicker needs < ~1 mm; everything else here keeps >= a few mm (mostly >= 2 cm).
- **NEW `test/zf_rays.py`** (= tmp zf3, bvenv): sampled rays round treehouse/climb/sinkhole, skips views from inside solids, flags
  exact coplanar duplicates too.  Final: exact 2 -> fixed afterwards (bracket arms), <1 cm 1, <2 cm 6 (layered trim, harmless).
- **NEW `test/inverted_faces.py`**: inside-out faces in any GLB.  Left: own_treehouse siding 56 (side walls hidden between houses),
  own_trunk_back 2 big triangles (old, untouched).

### 11.3 STILL TO DO
1. Ask the user to test the branch in Otherside (test page nightglyders_v11test.html loads models from the branch).  Things to
   look at: the treehouse windows/doors/railings/halls, the new signs, the lift to "Treehouse", the climb, the Updraft.
2. Only with his OK: copy the branch's *.glb.gz + nightglyders.html (BASE main) to main (or he merges the branch on GitHub).
3. Known small things: 8 "sink" spots at the very tips of the upturned tier-roof eaves (visual lip a little past the solid -
   only if someone lands exactly on the tip); 4 walk-through spots on treehouse decoration (sim wall check).
4. Nice-to-have (section 9): raise canopy_cluster leaves in front of the Glyde Point if the view is blocked; "Rest" signs (wd_rest)
   at the climb's rest ledges.
5. own_pack.py T0 is still 2026-12-08 20:40: everything built after it is re-packed (identical bytes for unchanged ones).

### 11.4 Build order (adds to 10.5)
  python3 scripts/own_suntex.py glass2           (glass textures)
  bvenv/bin/python scripts/words4.py --only-new   (the 4 wayfinding words)
  bvenv/bin/python scripts/own_th2.py             (imports own_kit; kit pieces are built + cached in-process)
  python3 scripts/fix_winding.py <glb...>         (only for old models built before the box_geo fix)
  then make_mml.py -> own_pack.py -> node test/run_test2_v11.js -> sim.py quick -> test/bots11*.py -> test/zf_exhaustive.py

## 12. v11d (2026-12-13) - "everything looking nice": the tree's bark fixed, the lift pod, roof solids
The user (looking at the hero picture): "the tree roots in the back look unfinished and have a lot of brown spots ... run
through the entire build and fix what needs to be fixed".  A render tour of the whole world was done (island, trunk, crown,
Root Hall, hearth, village, cave, sinkhole, canopy, far view; prev/tour_*.png).

### 12.1 The root cause of the brown / magenta / flat-cyan blotches on the tree (FIXED)
- trunk_base_e / trunk_mid_e / crown_fork_e (and their Meshy originals *_d) have their colour UVs (TEXCOORD_1) QUANTIZED TO A
  ~120-TEXEL GRID: an old packing pass put the tiling normal-map UVs (range ~-60..60) and the 0..1 atlas UVs into ONE shared
  16-bit range.  93-96 % of the triangles had ZERO texture area (one texel stretched over the face) = jagged patches.
  The cleaned *_e copies were also scrambled on top of that (9-25 % of triangles ran off the texture).  It was LIVE on main.
  No unquantized original exists here (re-downloading from Meshy needs MESHY_KEY - ask the user first).  New packs use -vtf
  (float UVs) so this cannot happen again.
- Fix, two scripts (both in src/scripts):
  1. `own_uvfix.py` - rebuilds each cleaned piece as its untouched original with only the cleaned triangles (triangle
     matching; 0 unmatched), originals of the cleaned inputs kept in ng/bak/.  Also used for **elevator_pod_e** (the lift
     pod: 19 % collapsed, its original `elevator_pod` is clean) -> the pod now shows its real texture.
  2. `own_barkbake.py` (bvenv, ~70 s a piece) - Blender Smart UV on the WELDED mesh (faces that collapse when welded are left
     out - they made Blender hang), tight concave pack (35-38 % coverage, ~13 cm texels at 4096), then paints NEW bark in
     world space into it: navy/indigo strands running up the tree, slow purple + teal variation, ray-traced crevice shadow,
     thin gold veins, sparse thin glowing cyan cracks, tiny glowing lichen; conservative raster (sliver triangles get their
     own colour).  Writes a fresh GLB: TEXCOORD_0 = old tiling UVs for the bark normal map (kept, with its transform),
     TEXCOORD_1 = new atlas for base + emissive.  Order: `python3 own_uvfix.py` THEN `bvenv/bin/python own_barkbake.py`.
- New checks: `test/uv_wrap.py` (atlas UVs running off the texture), `test/uv_collapse.py` (collapsed texture triangles).
  After the fix only unused *_d / test files and our deliberately plain-coloured prop parts show up.
### 12.2 Other fixes
- Tier roof solids now follow the curved pagoda profile out to the eave beam (were a straight slope: landers sank at the
  upturned eave tips; sim sink spots on the treehouse 8 -> 1 = the lookout spire tip).
- own_trunk_back: 14 inside-out triangles turned round (fix_winding.py).
### 12.3 Checks: page test no FAIL; sim.py quick closed solids PASS, bots 16/16; bots11b all PASS.
### 12.4 Still open / ideas
- Still the user's test in Otherside, then main only with his OK (section 11.3).
- Not bugs, left as designed: the canopy's hanging brown seed pods, the limbs' cyan/orange veins; the cave wall's 120 m glow
  tile; my preview renderer has no lights, so the inside of the trunk renders very dark (in-game lighting differs).
- canopy_cluster has no landing solid (351 "sink" spots - you fall through foliage by design).

## 13. v11e (2026-12-13) - "something fun to do on the 2nd and 3rd floors": BOUNCE MUSHROOMS on the Hearth + Village decks
User asked: "there isnt much to do on the 2nd and 3rd floors... add something fun to do on each level". Picked (AskUserQuestion):
floors = Hearth + Village decks (the lift stops between the Root Hall and the treehouse), activity = bounce mushrooms.
### 13.1 What is in the world (both decks, same design; Hearth = violet caps, Village = teal caps)
- A 19 m GIANT MUSHROOM TOWER on each deck (`own_btower_v` / `own_btower_t`, 7.7k tris, all Blender, no primitives): swaying
  S-bent stem with fibre texture + faint glow rings, a glowing helix vine with buds, a big bracket-fungus SHELF at 9 m (spotted
  top, gill underside, glow rim), two decorative back brackets, and the SECRET LOOKOUT cap at 18 m (gills, fins, a rim of 13
  little glowing mushrooms with a gap where you arrive, a stump in the middle, baby mushrooms). Collider `own_btower_col`
  (closed prisms, 1.8k tris) as a static in S, so sim.py sees it.
- Two BOUNCE MUSHROOMS per tower (page code, world2.js block "v11e BOUNCE MUSHROOMS"): A on the deck at local (0,0,9), B on the
  shelf at local (4.587, 9, 3.212). Hop on a cap -> it squashes (170 ms), springs back, and the cap glides UP 8.35 m in 1.5 s
  (glide() = moving floor, you ride it) while the stem stretches; it holds 4.2 s at the top (cap top 0.25 m above the next
  floor - just step off), then sinks back in 3.6 s; ignores touches while busy. Rising notes play. Parts: own_bsh_base,
  own_bsh_stem (1 m, stretched with sy), own_bsh_cap_v/_t; 2 invisible pads per cap (2.9 x 0.5 x 2.9, ry 0 and 45).
- The GLOW SEED (own_bseed) bobbing/spinning on the stump: touch it -> "You found it!" over YOUR head only (sign(), visible-to),
  a 4-note chime and a moth burst (2.5 s cooldown on the chime/moths).
- Signs: "Bounce Mushroom" (wd_bounce) bobbing by the deck mushroom, "Secret Lookout" (wd_secret) turning over the top.
- Layout: meshy/v3/own_bounce.json (src/data/v3) - per level c + ry (local +z points at the deck doorway), plus S, L, cap_top,
  H, A, B, seed, sign positions. Placement search: src/climb/bounce_place.py (needs a clear 11 m disc + 24 m of air above).
### 13.2 Files
- `src/scripts/own_bounce.py` (bvenv): towers, colliders, bounce parts, seed, writes own_bounce.json from tmp/bounce_place.json.
- `src/scripts/own_shroomtex.py`: textures own_shcap/_shcapt/_shstem/_shgill (_c/_e/_n) in src/tex.
- `words4.py --keys wd_bounce,wd_secret,wd_found` (only rebuilds those words).
- make_mml.py: adds the towers as statics, DATA.BNC, the new models to the extra list, the words.
### 13.3 Checks (all pass)
- `node test/run_test2_v11.js`: 54 PASS, no FAIL. New bounce checks: counts, cap at rest on 2 solid pads, springs up, a 2nd
  touch while busy is ignored, sinks back, bounces again, the seed sign is visible only to the toucher.
  Fixed a TEST bug on the way: the solo Roost Rush check marked lit roosts "_done" forever, so when a later round re-lit the
  same roost the test never touched it (only showed up because the seed's moths shift the seeded rnd() sequence). It now
  detects a new round when the roosts go from unlit to lit. The page itself was fine.
- `sim.py quick`: closed solids PASS (35 files incl. own_btower_col), bots 16/16.
- `test/bots11e.py` (new): both towers - clear air over each cap's lift, cap tops 0.25 m over the next floor, and the full
  route deck -> jump on A -> ride -> step onto the shelf -> walk -> jump on B -> ride -> lookout -> touch the seed: PASS.
- Renders in src/climb: v11e_deck (+ v11e_deck2 from the doorway: the sign straight ahead), v11e_shelf, v11e_look, v11e_village (village A mid-bounce), v11e_bounce (hearth A at the top).
### 13.4 Still open
- The user's test in Otherside (nightglyders_v11test.html loads from this branch). Tune by feel: UP/HOLD/DOWN in world2.js,
  H (keep cap top = next floor + 0.25). Then main only with his OK.
- Hearth deck: the entry tunnel tube (own_tunnel1) lies diagonally between the deck doorway and the tower. With the first
  facing the deck mushroom stood right behind it (hidden, and a bot walking from the doorway got stuck on the tube). Fixed by
  TURN = {"1": -60} in own_bounce.py placement(): the Hearth tower is turned 60 deg so its deck mushroom stands in the open
  corridor left of the tube's end. The "Bounce Mushroom" sign now has its own per-level facing (levels[].sign_ry, page uses it)
  so it always faces the deck doorway. bots11e checks: doorway -> deck mushroom walk (straight), sign in view from the doorway
  and facing it, cap comes into view on the way (Hearth 12.3 m away, Village 13.8 m). Map tool: src/climb/deckmap.py.

---------------------------------------------------------------------------------------------------------------------------------
## 14. v11f / v11g (2026-12-20) + THE OPEN LIST - READ THIS FIRST (written by the AI that continued from v11e)
Working folder was rebuilt per 10.2 at /home/claude/ng (the older v10 folder was moved to /home/claude/ng_v10). own_pack.py REPO now
points at the branch worktree /home/claude/v11 and T0 was reset to 2026-12-20 05:10. main is still v10.2 (+ handoff notes) - the
user tests the BRANCH through nightglyders_v11test.html.

### 14.0 New standing rules from the user (2026-12-20)
- "MAYBE TELL ME BEFORE YOU PUSH A GOD DAM UPDATE. DONT JUST DO IT WILLY NILLY": describe the batch and ASK (AskUserQuestion) before
  pushing to GitHub or copying files to his PC. Work freely in the working folder / local commits.
- Deliver (after his OK) straight to his PC via the desktop bridge: C:\Users\Doni\Desktop\Otherside MMLs\nightglyders_v11test.html
  (game pages with his other games) and ...\Otherside MMLs\remotes\nightglyders_remote.html. He serves that folder through ngrok
  (wss://stoppage-granite-bobbing.ngrok-free.dev/<file>).
- Sound: ON by default; the remote has SOUND (all) + per-kind switches (branches, elevator, ambience, fire, game, effects).
  "the elevator should still have sound".
- "we need things looking AAA"; no primitives for visuals; colours must match the tree (navy/indigo bark, cyan veins, violet glow).

### 14.1 Done in v11f/v11g (pushed to the branch with his OK, commit 3234efa)
- Lit branches pre-load (world2 `preload`): fixes "branch turns invisible the first time I jump on it".
- Riding moths face the way they fly (RIDE circle heading = 180 - phase; mothLift turns with glide()).
- Lift panel lower/inward so "Treehouse" is not cut by the pod roof.
- Sound system (core: SND_CATS, MUTE, audible(), soundRefresh; commands `sound on|off`, `sound <kind> on|off`; remote buttons).
- Night sky switch (`sky on|off`, remote NIGHT SKY) - removes ng_sky + moon.
- Treehouse furniture (D.THP), wayfinding signs (D.THS) and fires (D.THF) moved from ZONES.t to STAGE: the user never saw them (the
  zone never switched on for him - the position probe looks unreliable in Otherside) while their solid boxes were there =
  the "invisible object" he hit. Golden sky still in ZONES.t but now ALSO switched on by touching own_crown_col / own_treehouse_col
  (touchZone in world2.js; any other static collider touch ends it).
- Bounce-mushroom towers recoloured (own_shroomtex.py stem: navy bark + sparse cyan veins; gills darker) -> own_btower_v/_t,
  own_bsh_* rebuilt; FV per-file cache versions in nightglyders_src.html url() (bump only files that changed under the same name).
- NightGlyders sign text centred (x + 0.101*s, s 1.95, z +0.48).
- Roost Rush how-to-play lines (wd_rr1..5 + wd_roostrush) at the rope-ramp top and the Updraft landing (will go with Roost Rush).

### 14.2 OPEN - in priority order
1. **THE CAVE RAID (user: Roost Rush "sucks", replace it)**: port the Ice Castle raid "THE CRYSTAL EMPRESS" (his file
   ice_castle.html, RAID module ~ lines 330-1166, models icr_*/icq_* in github dinopawnz/icecastle) into the cave, RESKINNED:
   boss = **Corrupted Root Guardian** (huge twisted root/bark golem with glowing veins rising from the cave floor; build in Blender,
   no primitives), platforms/banners/tablets in NightGlyders style. REMOVE Roost Rush + its lily pads/roosts entirely.
   NO SONG for now (remove ic_raid_song*), he will send a new one. The cave is huge (own_cave spans x/z +-335, y -113..-12) so the
   206 m arena fits; arena floor/platform heights must be re-based to the cave floor (-110) or the arena level. Make the CAVE
   BRIGHTER so people can see (emissive boost / glow on own_cave + lily lake, maybe a few big glowing crystals/mushrooms).
   Also his bug report on Roost Rush (moot after removal): landing on a lily pad as the floor rises, the pad drops and you fall.
2. **Branches to the next floor** ("cut holes in the floors so we can arrive to the next floor by running up the branches"):
   measured: every route's down-branch (city.json route[k].path_dn) ends UNDER the next floor - route0 ends r 63.6 y 75.7 under
   the Hearth deck (79.76; the deck own_deck1 covers r 73-110 at az 143 and the trunk_base bark bulges over the branch at r 71-77),
   route1 ends r 42.5 y 155.5 under the Village deck (159.52, deck covers r >= 52), route2 ends r 58 y 231.5 under the crown floor
   / crown_fork bark. Plan: a BOUNCE MUSHROOM (reuse the v11e bounce code, make it a function) on each branch crest where the column
   above is clear to the deck underside (route0 path_dn[33]: r 80, y 68.4, rise 11.4; route1 path_dn[34]: r 56.1, y 149.4, rise 10.1 -
   COL rays up hit only the deck), plus a round HOLE cut in the deck right above (own_deck.py builds coarse wedge grids: clip the
   triangles against the circle with shapely + constrained_delaunay_triangles, interpolate UVs, add a carved wooden collar + glow
   ring, then rebuild own_deck1/2_col with own_solid per own_cols.sh). The hole is also the way DOWN onto the next up-branch.
   Oddity to check first: VIS rays up from those path points hit a limb_long surface 7-8 m above (normal facing down) - verify the
   branch visuals vs the walking line at those spots before placing anything (render it).
   Route2 (to the crown) needs its own solution (crown fork bark rim over the crest).
3. **Hanging pod houses** (pod_house, D.POD 18 pods under the boughs): "make those little houses ... roomier and have a way for
   players to enter inside of one to hang out and sleep" -> our own Blender pod house: bigger, an open arched doorway you can glide
   into, a walkable floor (closed collider), a nest bed + glow lantern inside; keep the hanging look (curly stem).
4. **Mushrooms all round the tree for exploring**: "add mushrooms around the tree so players can jump on them to go fully around
   the tree or explore stuff ... get to unique places by jumping and gliding" and move the shelf_fungus stacks that sit against the
   trunk leading nowhere into stepping-stone chains between branches.
5. **Butterfly boarding spot**: "an area where we could easily jump onto one of those butterflies" (a perch/deck where a riding moth
   passes low and slow).
6. **Overhead branch only visible when close** (screenshot in src/climb/ingame_cd46c1cd.png) - still unexplained (route limbs are in
   STAGE, not a zone); might be the lit-model download (fixed by preload) or Otherside culling.
7. **Front entrance** (item 22): arch vs rectangular hole at the Root Hall gate.
8. Ask him to test v11g; later merge the branch to main ONLY with his OK.

## 15. v11h (pushed 2026-12-20 evening, owner approved)
- **Deck openings:** the arriving glide branches (#1 into the Hearth deck, #4 into the Village deck) used to run under the decks.
  - `own_deckholes.py` computes the outline: a corridor over the branch's real top line + where the branch pokes through the planks. Output: `deck_holes.json`.
  - `own_deck.py` cuts it out (`own_cut.py`) and adds a carved collar, a cyan inlay and gold lamps.
  - ALWAYS run `own_solid.py` for both decks after `own_deck.py`: it overwrites `_col` with an open sheet.
  - `path_dn` in `city.json` is a stale guide inside the branch. The real walking line is the proxies crest; see sim "route k by the branch's real top".
- **Glowcap Trail:** 80 floating caps right round the tree at Village level (route-3 branch #6 -> bough #24 -> glide caps -> #22 -> #23 -> Village deck end, through a gap in the end rail).
  - Plan: `own_trails.py` (bot-checked). Models: `own_trails_build.py` -> one merged `own_trail` + `own_trail_col`.
  - The 22 trunk shelf fungi (tag "fungus") are dropped in `make_mml`.
- **Pod houses:** `own_podhouse.py`.
  - The Meshy pod gets a doorway cut (`own_pod_shell`; textures shrunk by `own_podshell_tex.py`), a room `own_pod_in` (nest bed, lantern, vines, rug) and solid `own_pod_col`.
  - Scale 10. The door direction comes from `own_pod_orient.py` (a clear glide line in from a branch) -> `own_pod_ry.json`.
  - Pods no longer sway.
- **Moth Ride:** `own_mothride.py` plans the route (island landing mushroom -> Hearth -> Village, clear of everything) and builds `own_moth_landing`.
  - The moth is `D.MRIDE` in `world2.js`. The deck rails have gaps at the stops.
- **Front door:** `own_gatefacade.py` adds a bark facade filling the square hole + a gothic root arch, lanterns and moss.
- **Zones:** trunk/cave zones are OFF by default, because the probe misplaced the owner and he saw empty rooms.
  - `zones on|off` command + ZONES button on the remote.
- **Tests:** sim 25/25 bots pass (new: real-top routes, trail legs, pods, moth ride). Page test 65 PASS.
- **NEXT:** the cave raid (Corrupted Root Guardian), see section 14.

## 16. v11i (pushed 2026-12-20 night, owner approved) - THE ROOT GUARDIAN raid in the cave (Roost Rush removed)
- **Raid:** the Ice Castle raid ported and reskinned. `src/scripts/raid_src.js` is the castle raid source; `raid_port.py` turns it into `raid_ng.js`, which `make_mml.py` injects at `/*RAID*/` in `world2.js`.
  - Arena centre `RAID_C = [0, -109.98, -130]` (cave floor), ~200 m across; nearest cave wall ~14 m past its edge, ~97 m headroom. Zone-c props within 112 m are dropped.
  - Nothing is there until the host presses OPEN THE ARENA on the remote (`raid` command). Wall pads are made at fightStart so players can walk in while it boards. CLOSE folds it away.
  - No song (`MUS.on false`) until the owner gives one. Sounds use `df_*.mp3` (repo root); remote switch RAID.
- **Boss models (Meshy, owner's account):** `own_rootguardian.py` -> `rg_body`, `rg_fist`, `rg_base` (the figure Meshy put on top of the mound is cut off). `own_rgglow.py` adds an emissive picture so veins/crystals glow in the dark cave.
- **Arena skin:** `own_raidtex.py` swaps the snowflake mandala for a root sigil and the snowflake tiles for leaf runes. `own_cavebright.py` brightens the cave.
- **Remote:** Roost Rush + Music panels replaced by the Root Guardian raid panel and a raid scoreboard.
- **Tests:** sim 24/24 bots (cave bot walks lift pod -> arena middle), page test 69 PASS, `src/test/remote_test.js` PASS.

## 17. v11j (pushed 2026-12-21, owner approved) - lit lanterns + lived-in pods
- **Lanterns:** `own_lanternlit.py` -> `seed_lantern_lit` (amber panes emissive strength 7). All 66 tree lanterns + 5 elevator call lanterns use it by default; `lights lanterns off` swaps them back to plain `seed_lantern` (src swap, nothing hidden).
- **Pods:** `own_podwindows.py` (shell windows glow warm, from `own_pod_shell_base.glb`), `own_podglow.py` (warm wall/floor self-light + brighter lantern, from `own_pod_in_base.glb`; the doorway rim stays as it was). `own_pod_lights` = a loop of small bulbs under each pod's roof + a swag over the bed (from `own_lights.py pod`).
- **REJECTED by the owner:** fairy-light strings on the branches / trunk / deck rails ("looks like you wrapped the whole tree in christmas lights") and lights round the pod doors. `own_lights.py` can still build them (br/tr/dk) but they are NOT in the build - don't bring them back.
- **Remote:** "Lights" panel - ALL LIGHTS, LANTERNS, POD LIGHTS. Commands `lights on|off`, `lights lanterns|pods on|off`.
- **Cache:** FV ?v=12 for own_cave (v11i brightening never reached cached players), own_pod_shell, own_pod_in.
- **Tests:** page test 76 PASS / 0 FAIL, remote test PASS.

## 18. v11k (pushed 2026-12-21, owner approved) - darkness lift
- `own_lift.py`: the emissive picture of the bark (trunk_base_e, trunk_mid_e, crown_fork_e, own_trunk_back), both glide-branch models (limb_long, limb_long_c) and the deck planks/wood (own_deck1/2) = old veins x1.3-1.5 + the colour picture x0.3-0.5 (cool tint on bark, warm on planks). Sources kept as `<name>_prelift.glb`, so re-running never stacks. NOTE: if own_deck.py rebuilds a deck, re-run own_lift.py afterwards (delete that deck's _prelift first).
- FV ?v=12 on all lifted files. Players redownload ~27 MB.
- Next (owner agreed direction): fill the empty decks (glowing moss patches, root ridges, prop groups, lit paths), vary repeated canopy pads/lanterns, fix smeared close-up Meshy textures.

## 19. v11l (pushed 2026-12-21, owner approved) - dressed decks + hung lanterns/pods (after Antigravity's review)
- `own_deckdeco.py` (Hearth + Village decks): floor grid from rays (a cell is floor only if the first thing below is this deck's floor), WALKWAYS = 4.5 m round where the bots walked (`meshy/v3/deck_trace.npy`, made by `sim_trace.py`) + 4 m round branch holes. Builds:
  - prop groups off the walkways -> `meshy/v3/deck_deco.json` (make_mml adds them: hearths go to D.H (clickable song), bark critters to D.C (hop), the rest statics; big ones solid). Types: hearth circle (lotus hearth + 3 curved carved-bark benches), mushroom groves, critter nooks, lily lounges (lily tables + lily stools). NO tavern benches/barrels (review).
  - `own_deckdeco1/2` visual: mossy mounds (~12 cm, ragged edge, rim tufts, clustered spores - `tex/own_gmoss_*`), path stones with glowing seams + 2-5 cap glowcap clusters, flared root ridges from the trunk (tails sink into the planks) with shelf fungi/flora on the trunk wall.
  - RE-RUN ORDER: move deck_deco.json away + make_mml.py, then own_deckdeco.py, then make_mml.py (it must not read the world with an older dressing in it).
- `own_lamps.py` -> `own_hangers`: every lantern/pod hook rays up; something within 34 m (70 m for pods) -> twisted vine up to it; nothing -> carved-bark lamp-post from the deck rail / beside the avenue arching over the lantern. 5 pods have nothing above within 70 m (still float - ask the owner).
- `own_motes.py` -> `own_motes`: 16 glowing mote clouds (D.MOTES, one per deck group), turning + bobbing via m-attr-anim.
- Tests: page 80 PASS / 0 FAIL, sim 24/24 bots. 4 tiny z-fight spots where root tails dip into planks.
- Rejected by owner earlier and NOT used: fairy-light festoons. Not done: warm light pools (see-through layers).
