---
name: hpr-car-modding
description: Need for Speed Hot Pursuit Remastered (NFS HPR) car modding with DGIorio's Blender 3.6 add-ons and Criterion modding helpers - building a source .blend car into an HPR slot end to end (structure, wheelbase, wheels and stock tyres, lights and light channels, glass, badges, mirrors, plate, tuned Huracan Performante / Chiron material presets, skinning, steering and driver, effects, ID pass, export), plus VEH_<slot>_MS/EN/ENCMP.BIN bundle work (stats, gearbox cap, chase camera, paint, sound, moving wings, porting). Use for any NFS HPR / VEH bundle / car-slot modding task.
---

# NFS Hot Pursuit Remastered car modding

Every step of a car build is a **tested script** in `scripts/`. Run them in the order below; **never hand-write what a script does**
(material values, plates, tyres, glass, IDs). `audit_build.py` is the gate: a car is not done until it prints `AUDIT PASS`, and
each FAIL names the script that fixes it. Open a `references/` file only when a step needs it. Paths are relative to this skill.

## Two rules before anything else
1. **Use ONLY this skill's scripts** (`scripts/blender/*.py`, `scripts/bundle/*.py`), run as written. Do not write your own versions
   of them, do not copy them into a private workspace and edit them, do not hand-set material values. If a script fails, fix the
   input (or report the error) - the scripts carry the fixes for every mistake earlier test builds made.
2. **The car's folder is `%USERPROFILE%\Downloads\<Car> project\`, even when your environment has its own workspace**
   (Codex: not `Documents\Codex\...`; Claude: not a scratch folder). Every file of the car lives there.

3. **LOOK before you say "fixed".** The audit checks rules, not looks. After every material step run `render_check.py`, open the
   renders and compare them with the previous ones: black trim black, glass dark, lamps right, nothing white or missing that
   wasn't before. A file check ("textures exist and are wired") is NOT a visual check. Never report a fix you have not seen.
   Use `render_check.py <prefix> --close` (adds rear lamps, front lamps, side glass + badges, and the plate close-up) and render the
   SOURCE model the same way: every badge, lamp detail and window the source shows must still be there. Fix only what is wrong;
   never re-run a whole step on a build that already looks right (re-presetting everything is how trims turned white).

## Where things go
- **Every car gets its own folder in the user's Downloads: `%USERPROFILE%\Downloads\<Car> project\`.** Never anywhere else.
  Inside: `<Car>_as_sent.blend` (copy of the source, never edited), `<Car>_aligned.blend`, `reference_<slot>\`, `<Car>_<slot>_build.blend`,
  `work\`, `renders\`, `textures\build\`, `backups\`, `export\`, `release\`, `STATUS.md`.
- First time on a machine: `python -I scripts/check_setup.py "<Blender 3.6 blender.exe>"` (also checks the Criterion helpers).
- Each session: read only the car's `STATUS.md`; keep it updated (template `references/car-status-template.md`).
  Read `HPR_PREFERENCES.md` (car folder or its parent) if present; else use `references/preferences-template.md` and ask.

## The pipeline (new car, in this order)
Blender = `& "<blender.exe>" -b <file> --python scripts/blender/<script>.py -- <args>`. Back up before each step that saves.
1. **Ask** (once, as a short list of questions): slot (car it replaces, `references/slot-ids.md`); performance (stock, or accurate:
   real hp / weight / redline / top speed); colours; stock or own tyres (default stock); lamp colours (tail lamps red - default -
   and headlight tint, e.g. white/icy/warm); which effects to hide or duplicate (tail/reverse/headlight glows, boost); livery or paintable.
2. **Reference:** copy `VEH_<slot>_MS/EN/ENCMP.BIN` from the game's `VEHICLES` folder into `reference_<slot>\`, unlock (byte 0x08 -> 01),
   `bl_import.py -- <MS.BIN> reference_<slot>\ref_<slot>.blend`. Never copy-paste parts from it by hand.
3. **Wheelbase:** copy the source to `<Car>_aligned.blend`; `align_to_wheelbase.py --reference <ref> --save` (one axle ON the stock axle,
   model wheelbase kept). Check scale (metres) and orientation (front -Y) first.
4. **Identify** on the aligned copy, with renders you LOOK at: `classify_wheels.py`, `classify_lamps.py`, `classify_glass.py`.
   Correct their JSON from the renders. Find the steering wheel (by name, or note a box around it from a cabin render).
5. **Structure:** new empty `<Car>_<slot>_build.blend`; `create_structure.py --slot <slot> --reference <ref> --save`
   (Criterion helpers build Skeleton, ControlMesh, Effects, Driver from the game library; part/wheel empties get the stock values).
6. **Geometry:** `build_<car>.py` (start from `examples/build_gt1.py`): body into part 0, steering wheel kept as its own material,
   wheel parts per `classify_wheels.py` into the wheel empties placed at `work\wheels_pos.json`; drop the source tyres when stock tyres
   are used; keep UVMap/UV2Map/UV3Map and a white `VColor1`.
7. **Materials:** keep the source UVs (if any part shows one flat colour: `restore_uvs.py <Car>_aligned.blend`) ->
   `make_badges.py` (badges/lettering/decals) -> `apply_preset.py suggest` -> write `work\map.json` (lamp roles from `classify_lamps.py`:
   tail `taillight_red:G`, brake `taillight_red:R`, `:RG` only if one element does both; user lamp colours as `"tint": "#RRGGBB"`)
   -> `apply_preset.py map work\map.json` -> `classify_glass.py --assign` -> `find_mirrors.py --assign` ->
   `find_exhaust.py --reference <ref> --assign` -> `make_tyre_blur.py` (own tyres only: blur + generated normal from the tyre itself).
8. **Wheels and plate:** `fit_stock_tyres.py --reference <ref> [--outer-mm F,R from the real tyre sizes]`; `fix_wheel_winding.py`
   (mirrored right wheels must be wound like the left, else the tyre shows its inside in game); `split_shared_ids.py`
   (the exporter cuts names at the dot: a left wheel `<right ID>.001` IS the right Model, so the game shows the RIGHT mesh and
   UVs there; a left tyre whose local mesh differs - e.g. mirrored, with its own lettering - needs its own ID); `make_plate.py --reference <ref>`
   (stock plate of the vanilla car, snapped to the body, lit with the headlights; `--no-plate` for race cars).
9. **Textures, UVs and shading:** `prepare_textures.py`; `fix_uv_layers.py` (exactly UVMap/UV2Map/UV3Map/UV6Map - any other layer
   name zeroes the UVs in game); `transfer_normals.py <Car>_aligned.blend` (refuses if not lined up).
   **Livery cars: follow `references/livery.md`** (how the design is authored, `livery_atlas` preset, landmarks).
10. **Skin and seat:** `skin_build.py [--steer <names> | --steer-box ...] --render renders\chk` (look at it) then `place_driver.py --reference <ref>`.
11. **Effects** as the user asked: `effects_tool.py list`, then `hide|delete|duplicate --id/--kind` (boost: pick its id from list).
12. `tidy_materials.py`, then **`audit_build.py --reference <ref>`** until `AUDIT PASS`, and **`render_check.py --close`** - look at every render.
13. **`finish_and_export.py --reference <ref>`** in the background (6-7 min): audit -> Criterion ID pass -> post-ID fixes -> audit ->
    exporter probe (`check_export.py`: the UV channels the exporter really writes) ->
    export to `export\`. Only when the user wants an export; otherwise save the .blend.
14. **Performance** on the exported MS bundle: `python -I scripts/bundle/performance.py set <MS.BIN> release\ --power-to-weight
    NEWHP/NEWKG STOCKHP/STOCKKG --redline R --top MPH [--handling-from <donor MS.BIN>]` (torque, engine + aero top speed, gearbox cap
    together, shift points moved with the redline and checked so the box never hunts 3-4-3; `show` reads them). Then the chase camera etc. (`references/release-and-stats.md`). The user checks in game afterwards.
After any later ID pass by hand: `post_id_fix.py --reference <ref>` before exporting.

## Rules that break the car if ignored (the audit enforces them)
- **Blender 3.6 only.** Never open/save a build in a newer Blender: the file gets a newer header and 3.6 says "not a blend file".
- **Underside = the floor AND the wheel-well liners**: `underside` (dark, no specular). A white liner shows in game.
- **Deliberate value changes** (e.g. a lower caliper specular copied from another known-good car) go in `work\overrides.json`
  (`{"<material>": {"<prop>": {"value": [...], "reason": "...", "source": "..."}}}`) - the audit accepts only recorded overrides.
- **Evidence is labelled**: viewport / audit / exporter probe / re-import / in game (the user). Never "works in game" before the user says so.
- **Never add resource entries**; counts per type <= stock (`tidy_materials.py`, then atlas). Keep the stock Model slot/LOD layouts.
- **Materials only through `apply_preset.py`**, which: takes the car's colour texture from the source material's real colour input
  (never a mask, a normal map or a library texture), bakes Mapping-node tiling into the UVs (else carbon/trim is warped), gives
  grilles/trim/carbon/exhaust/tyres a normal (the source's, converted to HPR format, or generated from the texture), and gives every
  non-lamp a black lightmap. **Exterior vs interior:** outside carbon = `carbon` (the One:1's exterior carbon values), outside
  plastic/trim with its own atlas = `textured_trim` (the Huracan Performante's exterior trim values), plain black plastic =
  `matte_black_trim` / `trim_1bit`. `interior` (Phong) is for the CABIN ONLY - never carbon or body plastic (the audit fails it).
  Lamp housings, rings, reflectors and grille cells inside lamps are `unlit_lamp` (never glow, lights on or off).
- **Never copy a reference car's texture** (Huracan, One:1, Chiron carbon/trim/atlas images) onto the new car - the audit fails on
  every one (`references/materials/reference_textures.json`). Each part keeps ITS OWN texture; only values and node names are copied.
- **Every role = the Huracan Performante material that covers that part on the Huracan** (paint DC_3C, carbon 2E_67, exterior trim
  C1_94, engine bay 3B_72, matte black 57_3B, grille 15_9F, interior DB_B5 (cabin only), underside 8F_19, badge A0_11, mirror 49_7A,
  cabin glass 36_73, lamp glass C9_71, rim 2D_97). Only tuned lamp/disc/caliper roles still come from the Chiron.
- **Only reference VALUES and node names, never another car's textures.** Every material comes from `apply_preset.py` (Huracan Performante /
  One:1 / Chiron library) or the stock car. Allowed library maps: generic AO/scratch/crumple/black lightmap/flat normal/disc spec; plate texture on the plate only.
- **A normal map is never a colour texture.** RGB normal maps don't go in HPR normal slots (X in alpha, Y in green) - leave them empty.
- **AO slots never black** (`EB_1B_16_5D` / `89_20_8C_6D` are lightmaps: in AO they turn the whole car black). White AO = `13_94_2A_CA`.
- **Glass = exactly three groups:** (1) ALL cabin glass - windscreen, side, rear and front windows - is ONE material with the
  windscreen values (the lighter side-window values render opaque); (2) clear lamp glass + engine-bay glass, one material;
  (3) red tail glass, own material, **never glows** (self-illumination 0). Reflectors are unlit, never part of the tail glass.
- **Tail/brake lamps must be red themselves**: a white lamp texture behind red glass reads white when off and pink when lit -
  `apply_preset.py` makes a red-tinted copy automatically. Only lamp elements glow; housings, rings, reflectors, indicators don't.
- **Lights:** R = brake, G = headlight/running (tail lamps: G with a red glow), B = reverse. **Tail and brake are separate** (tail G,
  brake/third brake R) unless one element does both (RG). Lamp roles come from `classify_lamps.py` + its renders, not guesses.
- **Lamps keep their texture**: the source lamp atlas with the source UVs (never collapsed to one spot = "texture gone"); tail/brake
  lamps red-tinted; headlights neutral white (1,1,1 on G) unless the real car or the user says otherwise - never a warm/yellow
  tint by default. Inner bulb covers / a second glass layer behind the lens get clear headlight glass (C9_71_A5_43), checked
  separately from the outer lens: a right light colour still looks dark through two tinted layers.
- **Tyre tread:** tread faces must sample plain unprinted rubber (a padded atlas region matched to the sidewall rubber), on a
  tread-only material with zero specular; smooth the rubber seam normals (keep sidewall normals/UVs). A converted normal map that
  is all (0,0,0) is invalid - use the shared neutral normal E7_A5_A4_93 (the audit fails on it).
- **Effects transfer:** to copy effects from an exported bundle, read only its GraphicsSpec and rebuild just the Effects
  collection (IDs, transforms, sensor links) - no full vehicle import; check group/placement counts match.
- **Never NULL BLACK.** A pure-black colour (a black library lightmap in the diffuse slot, a 0,0,0 solid) renders as a flat hole
  in game. Black trim = dark grey (`apply_preset.py` lifts it to the black floor, linear 0.018; the audit fails on null black).
- **Lamp faces that are not a working lamp** (unused bars, inner blanks) go to the unlit housing material, never onto the tail
  material (the red bleeds onto them). Housing/outline around tail lamps stays black.
- **Badges are never deleted.** A badge that is a shaped plate with dark-on-dark lettering (e.g. a side "Z06") stays SOLID:
  `make_badges.py` keeps it (KEEP line) instead of cutting it out to nothing; give it the source normal (the lettering is in it).
- **Plate** = the WHOLE stock plate (all its faces, stock size), on the body (1-4 mm), lit (green lightmap). **Badges** are cut-outs
  (real alpha), never squares. **Exhaust tips** use the stock car's exhaust values (`find_exhaust.py`).
- **Wheels:** stock tyres by default at the STOCK outer size (the car stands on the game's physics wheels: a bigger tyre sinks into the
  road; the audit checks every tyre bottom against the stock ground), bead 10 mm under the rim lip, centred on the rim; own tyres
  use their own colour, blur and (generated) normal textures, never the vanilla tyre's; wheel empties at the rim centres; every wheel
  part on a Vehicle_Wheel_* shader; wheel decals in the wheel meshes. **One axle on the stock axle.**
- **Skinned**: every vertex weighted (root bone), steering wheel on the steering bone, bone head at the wheel centre, driver placed.
- **Hex IDs**: every material/texture/model name must be AA_BB_CC_DD (the exporter stops on anything else).
- **Change only what the user reported**; never claim it works in game ("not tested in game" until they say so).

## Token rules
Never print whole dumps: write files, then search. Blender always headless (`-b`). Long jobs in the background, no polling.
One script beats several exploratory calls. Findings go in `STATUS.md`.

## Where things are
| Task | File |
|---|---|
| Every script and its usage | `references/scripts-index.md` |
| Wheels, lights, glass, badges, effects: rules and tools | `references/wheels-and-lights.md` |
| Materials: shader per part, values, lessons | `references/materials-and-lights.md` + `references/materials/` |
| Requirements, add-on API, project layout | `references/tools-and-paths.md` |
| Which stock bundle to use | `references/reference-bundles.md` |
| Exporter structure, build details | `references/build.md` |
| Release, stats, gearbox cap, camera, porting | `references/release-and-stats.md` |
| Colours and paint | `references/paint.md` |
| Sound, effects details, moving wings | `references/sound-effects-aero.md` |
| Finished mods (Chiron, Regera, Huracan) in detail / tuned numbers | `references/samples.md`, `references/case-studies.md` |
| Slot ID -> car | `references/slot-ids.md` |
| Worked build/release scripts | `examples/` |
