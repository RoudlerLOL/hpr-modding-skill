---
name: hpr-car-modding
description: Need for Speed Hot Pursuit Remastered (NFS HPR) car modding with DGIorio's Blender 3.6 add-ons and Criterion modding helpers - building a source .blend car into an HPR slot end to end (structure, wheelbase, wheels and stock tyres, lights and light channels, glass, badges, mirrors, plate, tuned Huracan Performante / Chiron material presets, skinning, steering and driver, effects, ID pass, export), plus VEH_<slot>_MS/EN/ENCMP.BIN bundle work (stats, gearbox cap, chase camera, paint, sound, moving wings, porting). Use for any NFS HPR / VEH bundle / car-slot modding task.
---

# NFS Hot Pursuit Remastered car modding

Every step of a car build is a **tested script** in `scripts/`. Run them in the order below; **never hand-write what a script does**
(material values, plates, tyres, glass, IDs). `audit_build.py` is the gate: a car is not done until it prints `AUDIT PASS`, and
each FAIL names the script that fixes it. Open a `references/` file only when a step needs it. Paths are relative to this skill.

## Where things go
- **Every car gets its own folder in the user's Downloads: `%USERPROFILE%\Downloads\<Car> project\`.** Never anywhere else.
  Inside: `<Car>_as_sent.blend` (copy of the source, never edited), `<Car>_aligned.blend`, `reference_<slot>\`, `<Car>_<slot>_build.blend`,
  `work\`, `renders\`, `textures\build\`, `backups\`, `export\`, `release\`, `STATUS.md`.
- First time on a machine: `python -I scripts/check_setup.py "<Blender 3.6 blender.exe>"` (also checks the Criterion helpers).
- Each session: read only the car's `STATUS.md`; keep it updated (template `references/car-status-template.md`).
  Read `HPR_PREFERENCES.md` (car folder or its parent) if present; else use `references/preferences-template.md` and ask.

## The pipeline (new car, in this order)
Blender = `& "<blender.exe>" -b <file> --python scripts/blender/<script>.py -- <args>`. Back up before each step that saves.
1. **Ask** (once): slot (car it replaces, `references/slot-ids.md`), stats, colours, stock or own tyres (default stock), lights,
   effects to hide/duplicate, livery or paintable.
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
7. **Materials:** `make_badges.py` (badges/lettering/decals first) -> `apply_preset.py suggest` -> write `work\map.json` (lamp roles from
   `classify_lamps.py`) -> `apply_preset.py map work\map.json` -> `classify_glass.py --assign` -> `find_mirrors.py --assign` ->
   `make_tyre_blur.py` (own tyres only).
8. **Wheels and plate:** `fit_stock_tyres.py --reference <ref> [--outer-mm F,R from the real tyre sizes]`; `make_plate.py --reference <ref>`
   (stock plate of the vanilla car, snapped to the body, lit with the headlights; `--no-plate` for race cars).
9. **Textures and shading:** `prepare_textures.py`; `transfer_normals.py <Car>_aligned.blend` (refuses if not lined up).
10. **Skin and seat:** `skin_build.py [--steer <names> | --steer-box ...] --render renders\chk` (look at it) then `place_driver.py --reference <ref>`.
11. **Effects** as the user asked: `effects_tool.py list`, then `hide|delete|duplicate --id/--kind` (boost: pick its id from list).
12. `tidy_materials.py`, then **`audit_build.py --reference <ref>`** until `AUDIT PASS`.
13. **`finish_and_export.py --reference <ref>`** in the background (6-7 min): audit -> Criterion ID pass -> post-ID fixes -> audit ->
    export to `export\`. Then the release script (`references/release-and-stats.md`). The user checks in game afterwards.
After any later ID pass by hand: `post_id_fix.py --reference <ref>` before exporting.

## Rules that break the car if ignored (the audit enforces them)
- **Never add resource entries**; counts per type <= stock (`tidy_materials.py`, then atlas). Keep the stock Model slot/LOD layouts.
- **Only reference VALUES and node names, never another car's textures.** Every material comes from `apply_preset.py` (Huracan/Chiron
  library) or the stock car. Allowed library maps: generic AO/scratch/crumple/black lightmap/flat normal/disc spec; plate texture on the plate only.
- **A normal map is never a colour texture.** RGB normal maps don't go in HPR normal slots (X in alpha, Y in green) - leave them empty.
- **AO slots never black** (`EB_1B_16_5D` / `89_20_8C_6D` are lightmaps: in AO they turn the whole car black). White AO = `13_94_2A_CA`.
- **Glass = exactly three groups:** (1) ALL cabin glass - windscreen, side, rear and front windows - is ONE material with the
  windscreen values (the lighter side-window values render opaque); (2) clear lamp glass + engine-bay glass, one material;
  (3) red tail glass, own material, **never glows** (self-illumination 0). Reflectors are unlit, never part of the tail glass.
- **Tail/brake lamps must be red themselves**: a white lamp texture behind red glass reads white when off and pink when lit -
  `apply_preset.py` makes a red-tinted copy automatically. Only lamp elements glow; housings, rings, reflectors, indicators don't.
- **Lights:** R = brake, G = headlight/running, B = reverse. Lamp roles come from `classify_lamps.py` + its renders, not guesses.
- **Plate** = the stock plate, on the body (1-4 mm), lit (green lightmap). **Badges** are cut-outs (transparent), never squares.
- **Wheels:** stock tyres by default, bead 10 mm under the rim lip, centred on the rim; wheel empties at the rim centres; every wheel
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
