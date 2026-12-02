---
name: hpr-car-modding
description: Need for Speed Hot Pursuit Remastered (NFS HPR) car modding with DGIorio's Blender 3.6 add-ons - building a source .blend car into an HPR slot, splitting wheels into tyre/rim/disc/caliper, identifying lights (head, DRL, tail, brake, reverse, indicator) and their light channels, tuned material presets (Huracan Performante / Chiron), ID-pass fixes, export, and VEH_<slot>_MS/EN/ENCMP.BIN bundle work (stats, gearbox cap, chase camera, paint and palettes, sound swaps, moving wings, porting to another slot). Use for any NFS HPR / VEH bundle / car-slot modding task.
---

# NFS Hot Pursuit Remastered car modding

The working knowledge from a series of finished HPR car mods. Keep this file in context; open a `references/` file **only** when the task reaches that topic. Paths below are relative to this skill's folder.

## First time on a machine
Run `python -I scripts/check_setup.py "<path to Blender 3.6 blender.exe>"`. It checks the add-ons folder (`HPR_ADDONS_DIR` or Blender 3.6's default), DGIorio's three add-ons, the game library, Python and numpy. Fix anything it reports before building.

## Start of every session
1. In the car's project folder, read **only** `STATUS.md` (current state, next step, open questions). If it's missing, create it from `references/car-status-template.md`.
2. Read `HPR_PREFERENCES.md` from the car folder or its parent if present (template: `references/preferences-template.md`). Otherwise use the defaults in that template, and ask the user about anything that changes the result (stats, colours, tyres, lights).
3. Do the step in "Next" or what the user asked, nothing more.
4. Use an existing script (`references/scripts-index.md`) before writing a probe. Don't read a script you only need to run: its first docstring line gives the usage.

## The working loop
1. The user names the car, provides the source `.blend` and picks the **slot** (the stock car it replaces; look it up in `references/slot-ids.md`).
2. Ask up front: stats, colours (slot palette / one / custom), sound, lights, livery or paintable, tyres (own or stock), moving wing, anything car-specific.
3. Inspect the source: scale (metres) and orientation (front −Y), then **`classify_wheels.py`** and **`classify_lamps.py`** with renders. Correct their JSON from the renders (`references/wheels-and-lights.md`).
4. Import the slot's reference bundle (`references/reference-bundles.md`) and build a complete **pre-ID** `.blend` (`references/build.md`). Pick materials with **`apply_preset.py`** (`references/materials/presets.json`). Send EEVEE renders.
5. **The user does the ID pass** (8-digit hex IDs with the add-on, then saves). From then on **fix in place only**: a small `fix_*.py` on their saved file, backup first. **Never rebuild** (it loses every ID and their edits). After every ID save run the post-ID fixes (`build.md` section 6.1).
6. The user may edit the blend (effects, driver, parts). Their save wins: re-read it before each fix.
7. **Export only after a clear go-ahead.** No diagnostic exports they haven't agreed to.
8. Release script → the user tests in game → rounds of in-place fixes or bundle tweaks. Update `STATUS.md` after every round.

## Hard rules (the game breaks otherwise)
- **Never add resource entries to an MS bundle**: any new entry crashed the game, even real stock IDs from another car. Edit in place and re-ID existing entries. Count entries **per type** (distinct Texture IDs) against the reference: ≤ reference.
- **Keep the reference's Model slot/LOD layout** on every part (slot count, 255 holes, LOD distances; only set used slots to 0). A changed layout made every effect vanish.
- Exporter rejects: non-hex names, `.001` names on materials/images, untriangulated faces, faces without a material, > 65,535 vertices per material, non-power-of-two or < 4×4 textures, index gaps, missing wheel placements. `validate.py` checks these.
- The ID pass resets the steering bone and byte-reverses library texture names, every time. Fix both after each ID save.
- HPR normal maps: X in **alpha**, Y in green. Flat normal = library `E7_A5_A4_93`. Never generate a flat-normal PNG.
- Glass shaders show no texture: print details (frit, logos, lens patterns) on their own decal or lamp layer.
- Moving wings only on slots whose stock car has one (or build on one and port).

## Honest reporting
- **Never claim anything works in game.** Report what you checked in Blender or in the bundle, plus "not tested in game". The user tests every build.
- Back up before every scripted change (`backups\<name>_before_<fix>.blend`; old release → `release_roundN_<tag>\`).
- **Change only what the user reported.** Unrequested tweaks (especially to lights) made things worse every time.
- Keep messages short. EEVEE renders only (Workbench shows no emission), each labelled with what it shows; look at them before sending.

## Token rules
- Never print whole dumps: write to a file, then search it. Tag prints (`FIX`, `CHECK`, `ERR`).
- Blender always headless (`-b`). Export (6–7 min) and other long jobs run in the background; don't poll.
- One small script that answers the question beats several exploratory calls. Use a false-colour render instead of asking.
- Put findings in `STATUS.md`, not in long chat replies.

## Where things are (open only when needed)
Section numbers inside the reference files ("section 7.2") refer to this table's "Sections" column.

| Task | File | Sections |
|---|---|---|
| Find a script and its usage | `references/scripts-index.md` | — |
| Requirements, add-on API, running Blender/bundle scripts, project layout | `references/tools-and-paths.md` | 3 |
| Which bundle to use as the reference for a slot | `references/reference-bundles.md` | 4 |
| Exporter structure, build recipe, post-ID fixes | `references/build.md` | 5, 6 |
| **Wheel parts and lights: tools, rules, channels** | `references/wheels-and-lights.md` | — |
| **Materials: shader per part, tuned values, light rules, lessons** | `references/materials-and-lights.md` + `references/materials/` | 8, 9 |
| Release script, stats, gearbox cap, chase camera, unlock/port, verification | `references/release-and-stats.md` | 7.1, 7.6–7.8 |
| Colours, palettes, paints, names (`paint_tool.py`) | `references/paint.md` | 7.2 |
| Sound swaps, dialogue, effects, moving wings | `references/sound-effects-aero.md` | 7.3–7.5 |
| Three finished mods in detail (Chiron, Regera, Huracán) | `references/samples.md` | 12 |
| Finished mods and their tuned numbers | `references/case-studies.md` | 10 |
| Slot ID → car | `references/slot-ids.md` | appendix |
| User style defaults | `references/preferences-template.md` | — |
| Worked build/release scripts | `examples/` | — |
