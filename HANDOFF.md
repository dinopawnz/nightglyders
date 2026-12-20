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
- DELIVERY (user, 2026-12-20: "you should do it yourself from now on"): put the files on his PC yourself via the desktop bridge -
  game page -> C:\Users\Doni\Desktop\Otherside MMLs\nightglyders.html (with his other games), remote ->
  C:\Users\Doni\Desktop\Otherside MMLs\remotes\nightglyders_remote.html. Copy the old ones into Otherside MMLs\_old_versions first.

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
22. [NOT DONE] THE FRONT OF THE TREE LOOKS BAD (user, 2026-12-20, screenshots src/climb/front_trunk_ingame.png and
    front_door_ingame.png): "the front of this tree looks really bad no?" - yes. (a) The trunk is covered in flat, bright purple
    patches: almost certainly the v9 dark-bark lining (own_trunk_back, scripts/own_backing.py) showing through the holes in the
    Meshy trunk pieces (trunk_base_e / trunk_mid_e). It reads as flat, untextured shards. Verify with a render from the arrival
    path, then either give the lining the trunk's own bark texture/colour or (better) build our own sculpted front trunk shell
    with real bark texture and glowing cyan veins like the branches, so there are no holes to see through. (b) The whole trunk
    reads as one dark muddy blob - needs vein glow, colour variation and rim light in its textures. (c) The front door: the thin
    cyan-edged root_arch stands in front of a flat RECTANGULAR hole (own_tunnel_gate) with a light background - the arch does not
    match the opening and the square corners show. Build a proper grand entrance: an arched opening cut to the arch's shape, a
    thick carved root/wood frame with glowing trim, steps/threshold, lanterns either side, path running into it. Keep the build
    facing the arrival point (user preference).
23. [FIXED v10.2, verify] "the first time i jump on a branch, it turns invisible for some reason until i jump on it again" - the lit
    branch is a separate model that had to download the first time (the dark one was already hidden). Now every swap-in model
    (limb_long_lit, limb_long_c_lit, own_perch, own_perch_lit) is pre-loaded microscopic at y -600 at build (20 s) and for each
    player 30 s after they join (world2.js `preload`, Spire firework method). If it still happens: also keep the dark branch
    visible until the lit one has been shown ~1 s (accept a moment of overlap).
24. [FIXED v10.2, verify] "the tree in certain places looks very scratched up" + circled flat bright purple patches on the trunk
    (screenshots src/climb/ingame_efb48ae0.png, ingame_2f333931.png): the cause was the MESHY TRUNK TEXTURES themselves -
    trunk_base_e's colour picture was 19% magenta smears (+5% in its glow picture). scripts/own_trunk_recolor.py paints them into
    the trunk's dark navy bark and removes purple glow (cyan veins kept); trunk_mid_e 1.5%. Also own_trunk_back lining darkened
    (new material bark_lining). Per-file cache versions added: `FV` map in nightglyders_src.html url() - bump only changed files.
    Still to judge in-game: remaining jagged cyan "scratch" lines in the Meshy texture/emissive; if still ugly, replace the front
    trunk with our own sculpted shell (item 22).
25. [NOT DONE] BRANCHES TO THE NEXT FLOOR: "you can climb these branches to the next floor but you should leave a hole or something
    so we can actually climb the branches and make it to the next floor without the need of an elevator" - some outside glide
    branches reach the next floor's deck but something blocks the way (probably the deck's rail/edge wall or the canopy/limb
    collider); find each place a route branch meets a deck (city.json routes / decks) and open a gap so you can walk off the
    branch onto the deck. ALSO: "this branch was always invisible to me ... sometimes when i look up, this branch isnt visible but
    sometimes it is if im close enough" (screenshot src/climb/ingame_cd46c1cd.png shows the long glowing branch overhead) -
    investigate: zone visibility groups (ZONES / visible-to in world2.js), the branch being in a zone that only shows near it,
    or Otherside culling very long models by bounding size/distance; make the climbing branches always visible.
26. [NOT DONE] HANGING POD HOUSES (pod_house, the seed-pod houses hanging under the branches, screenshot ingame_cd46c1cd.png):
    "make these little houses slightly larger and opened up the front door or opened up a hole in these so nightglyders could
    glide into them and actually stay in them and sleep in there. that would be awesome!" -> bigger pods, an open doorway you can
    glide into, a walkable floor inside (closed collider), a bed/nest/hammock inside, warm glow; keep them hanging (they are
    pods: D.?? / 'pods 18' in make_mml output).
27. [NOT DONE] MUSHROOM PADS: "in certain places there are these mushroom pads. it would be cool to place these around the tree in
    places so nightglyders can hop from branch to branch rather than placing them against the tree and they lead to nothing"
    (screenshot ingame_9fc339e7.png: the stacked shelf_fungus on the trunk) -> move/duplicate shelf fungus pads into stepping-stone
    chains between branches (walkable, closed colliders, jump distances per 8.3 limits).
28. [NOT DONE] "maybe also include an area where we could easily jump onto one of those butterflies that are flying around" -> a
    boarding platform/perch where a riding moth (D.RIDE, world2.js) passes close and low on its circle, easy to jump on.
29. [NOT DONE - user is waiting for it] Same as item 17, restated 2026-12-20 from the Root Hall (screenshot ingame_a9582bc8.png):
    "i dont think you added a way to get to the upper floors of the tree from inside the trunk. i see no platforms or anything that
    i can jump onto from this ground level ... no way to get to the hearth ring from down here unless i take the elevator. i thought
    you were going to add mushroom pads or something along the walls of the trunk so i can jump or glide my way up". Build 8.3.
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
