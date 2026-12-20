---
name: hpr-car-modding
description: Need for Speed Hot Pursuit Remastered (NFS HPR) car modding with DGIorio's Blender 3.6 add-ons and Criterion modding helpers - building a source .blend car into an HPR slot end to end (structure, wheelbase, wheels and stock tyres, lights and light channels, glass, badges, mirrors, plate, tuned Huracan Performante / Chiron material presets, skinning, steering and driver, effects, ID pass, export), plus VEH_<slot>_MS/EN/ENCMP.BIN bundle work (stats, gearbox cap, chase camera, paint, sound, moving wings, porting) and converting Burnout Paradise Remastered cars (PCPD police cars, racers, liveries) and Need for Speed Most Wanted 2012 (MW12) cars into HPR slots. Use for any NFS HPR / VEH bundle / car-slot modding task, including Burnout conversions, retries and fixes.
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
**Source is a Burnout Paradise car?** Stop here and follow `references/burnout-conversion.md`: it has its own pipeline (`scripts/burnout/`),
checks and siren, plate and driver rules, and replaces the steps and `audit_build.py` gate below.
**Source is a Most Wanted 2012 bundle (`VEH_<id>_HI.BNDL`)?** Read `references/mw12-conversion.md` first; it makes the source .blend.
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
- **Build in Blender 3.6, export in 3.6 or 5.1.** The 5.1 add-on pack (`hpr51` in Blender 5.1's add-ons) imports and exports HPR cars:
  `& "<5.1 blender.exe>" -b <build.blend> --python scripts/blender/do_export.py -- <car folder>\export` (checked on the Charger EV: the
  re-imported meshes, normals, UVs and textures match the 3.6 export). It only READS the build. The build/audit scripts are tested in
  3.6 only (`finish_and_export.py` too). Never save a build in a newer Blender: the file gets a newer header and 3.6 says "not a blend file".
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
  cabin glass 36_73 tint + 70_1E reflection, lamp glass C9_71, rim 2D_97). Only tuned lamp/disc/caliper roles still come from the Chiron.
- **Only reference VALUES and node names, never another car's textures.** Every material comes from `apply_preset.py` (Huracan Performante /
  One:1 / Chiron library) or the stock car. Allowed library maps: generic AO/scratch/crumple/black lightmap/flat normal/disc spec; plate texture on the plate only.
- **A normal map is never a colour texture.** RGB normal maps don't go in HPR normal slots (X in alpha, Y in green) - leave them empty.
- **AO slots never black** (`EB_1B_16_5D` / `89_20_8C_6D` are lightmaps: in AO they turn the whole car black). White AO = `13_94_2A_CA`.
- **Glass = exactly three groups:** (1) ALL cabin glass - windscreen, side, rear and front windows - is ONE material with the
  `windscreen` preset: dark AND low-reflection, `mGlassControls [0.04,0.15,2.5,0.25]` (reflection facing you, reflection cap, falloff,
  see-through). That is the Huracan Performante's pane tint with the reflection of its dark window glass `70_1E`. Never the pane's own
  cap of 1.0 (`36_73`): it made every window a mirror. Never see-through 0 (`70_1E` as is): opaque; (2) clear lamp glass + engine-bay glass, one material;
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
- **Gloss black = `gloss_black`, visible clear-coated carbon = `carbon_gloss`.** On the PaintGloss ColourOverride shaders
  `mEnvSpecularControls[2]` blends the sharp reflection (0) into a fully BLURRED one (1) - read from the game's shader code.
  `textured_trim` and `carbon` use 1: satin, reads as GREY in game. Never use them for piano-black plastic. `gloss_black` confirmed in game (user, 2026-12-19).
  `carbon_gloss` = the Chiron/One:1 carbon values (LightMultipliers 1.35, weave sRGB mean 0.08); never the stock Aventador's
  (LightMultipliers 5, weave 0.16): far too bright in game. New values: in-game check pending.
- **Lamp normals:** rips can carry sideways normals on LED strips (Charger EV: exactly +-1,0,0 on the lower tail strips): uneven, odd
  lighting with the lights OFF. Compare corner normals with the face normals on lamp materials; fix = even, rear-facing normals on strip + glass.
- **One UV per vertex in the export.** Faces that share a vertex but sit whole tiles apart look right in Blender and are SCRAMBLED
  in the exported bundle (Charger EV carbon). Never wrap UVs face by face; after any tiling/UV step run `unify_uv_tiles.py --save` (the
  audit fails on clashes). Check tiled carbon/grilles close up on a RE-IMPORT of the exported bundle, not only on the build file.
- **The user edits too:** before exporting, look for a newer hand-edited bundle/.blend of the car in Downloads (e.g. "<Car> Lightfix"). Build on it
  (patch only the changed resources: unpack_any -> replace -> pack) and take its effect positions over into the build file.
- **Body panels are not badges.** Rips put plain panels on the badge material (Charger EV: the whole rear bumper, 1.3 m2): the badge
  shader is chrome-like, so gloss black came out mirror-shiny. `make_badges.py` splits off any connected piece > 0.05 m2 as
  `BodyPanel_trim_N` (map it to `gloss_black`); on a finished build run `split_badge_panels.py --save`. The audit fails on any left.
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

## Exported shading, texture and movement checks
- Both HPR writers index by material and vertex. They can keep only one normal and UV tuple at each such vertex. Split actual mesh edges wherever hard normals or UV seams need distinct values. Preserve smooth curvature across continuous panels. Auto Smooth, custom normals alone and a nonzero UV probe cannot prevent discarded corner data. Run the full audit after edits and after any ID pass.
- Compare the original and finished model under the same reflective lighting from both sides and above. Inspect doors, pillars, arches, panel returns and the rear deck. When a game bundle is available, check the normals and UVs decoded from its renderables against the intended geometry and texture regions. Preserve unaffected materials. Keep paintable inserts and moving body panels on the body paint shader when they should match.
- Check the entire visible lamp from outside, including the lens and all layers in front of its emitter. A working channel behind an opaque cover is invisible. Confirm each intended strip on and off. Keep DRL diffusers separate from perimeter gaps and unlit amber reflectors. Apply clear lamp glass to clear reverse covers and B only to the actual reverse emitter. Never remap a cover to an opaque atlas just because a classifier calls it a reflector.
- Create the required UV layers before copying the vanilla plate. Preserve the reference plate UV3, check that its lettering is readable and check clearance across the whole face. Inspect each wheel with only its highest detail tyre visible. Retain the other LODs for export.
- For active aero, verify the actual AnimationList travel after packing. A Blender preview does not establish game travel. When re-exporting, reapply any required bundle edit. For Carrera GT, examples/regera_post.py wing uses a stock-only translation track and accepts lift in metres. Never run it twice on an already scaled track. Verify the returned stroke and rig attachments.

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
| **Burnout Paradise car -> HPR slot** (batch, sirens, plate, driver, sound, fixes) | `references/burnout-conversion.md`, `scripts/burnout/` |
| **Most Wanted 2012 car -> HPR slot** (import, MW12 materials/lamps/weights, traps) | `references/mw12-conversion.md`, `scripts/mw12/`, `examples/mw12_gallardo/` |
| Worked build/release scripts | `examples/` |

- Mirror faces always use their own mirror material. Use unchanged base clear glass values for headlight lenses, dark windscreen glass for cabin windows, and separate non-emissive red glass for taillights. Keep bulbs and light strips separate from lenses.
