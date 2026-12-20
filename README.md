# HPR car modding skill for Claude Code and Codex

An agent skill for **Claude Code** and **OpenAI Codex** that teaches the AI how to mod cars into **Need for Speed Hot Pursuit Remastered** with DGIorio's Blender 3.6 add-ons. It packages the working knowledge from a series of finished mods, the pipeline, the rules that keep the game from crashing, tuned material values, and the scripts.

> ⚠️ **Disclaimer:** mods built with this skill are **not guaranteed to be perfect**. The AI gets a car most of the way there, but
> every export still needs **a human to check it in game and fine-tune it** (lights, materials, wheel fit, effects, driver position…).
> Treat the result as a strong first draft, not a finished mod.

## What it does
- **Builds a car end to end** from a source `.blend` into an HPR slot, as a fixed pipeline of tested scripts, and **exports it**:
  structure (Skeleton, ControlMesh, Effects, Driver through DGIorio's Criterion modding helpers), wheelbase, wheels, lamps, glass,
  badges, mirrors, plate, materials, skinning, steering and driver, effects, ID pass, export.
- **A strict audit** (`audit_build.py`) refuses to call a car finished until nothing is wrong: no tyres, floating plate, black body
  (black AO), normal maps used as colour, glowing tail glass, unlit plate, fused glass, square badges, unskinned meshes, non-hex
  names, wheels off the stock wheelbase, too many materials, and more. Each failure names the script that fixes it.
- **Sits the car on the stock wheelbase** (one axle exactly on the vanilla car's axle) so it drives right.
- **Splits wheels** into tyre / rim / disc / caliper / decal, fits the **stock tyres** onto the car's own rims, or makes motion-blur textures for the model's own tyres.
- **Tells the lights apart** (headlight, DRL, tail/brake, third brake, reverse, indicator, housing) with the right HPR light channel, and
  **tells the glass apart** (windscreen, side and rear windows, headlight and engine-bay glass, red tail glass, reflectors).
- **Tuned materials**: the real Huracán Performante and Chiron Super Sport materials (values and node names, never their textures) per part, on the car's own textures.
- **Stock plate** of the vanilla car, snapped to the body and lit with the headlights; **badges** as proper cut-outs.
- **Burnout Paradise conversion** (new in 1.3.0): turns Burnout Paradise Remastered police cars and racers into HPR slots, with their
  liveries, wheels and engine sound. Original sirens are preserved, and every car gets plate-lighting and driver-position checks.
- **Most Wanted 2012 conversion** (early): import scripts and a worked Gallardo example; not exported or tested in game yet.
- **Driver and steering**: steering wheel skinned to the steering bone, driver placed from the stock driver.
- **Effects on request**: hide headlight/taillight glows, delete, or duplicate (e.g. nitro boost).
- **Bundle tools**: unpack/pack, compare, engine stats and torque scaling, gearbox top-speed cap, chase-camera swap, paint and palette editing, sound ports, slot porting, release checks.
- **Keeps sessions cheap**: the agent reads a short `SKILL.md` plus your car's `STATUS.md`, and opens a reference file only when the task needs it.
- Every car gets its own folder in your **Downloads**.

## Install (2 minutes, no experience needed)

**➡️ New to this? Follow the step-by-step guide: [INSTALL.md](INSTALL.md).**

Short version (Windows, works for Claude Code and Codex):
1. Click the green **`<> Code`** button above → **Download ZIP**.
2. Right-click the ZIP → **Extract All...** → **Extract**.
3. Open the unzipped folder (and the folder of the same name inside it), then double-click **`install.bat`** and type `1` (Claude Code), `2` (Codex) or `3` (both).
4. Close your AI app completely and open it again.

<details>
<summary>Advanced: install as a Claude Code plugin, or by hand</summary>

**Claude Code plugin** (in the `claude` terminal app):
```
/plugin marketplace add RoudlerLOL/hpr-modding-skill
/plugin install hpr-modding@hpr-modding-skill
```

**By hand:** copy `plugins/hpr-modding/skills/hpr-car-modding` into `~/.claude/skills/` (Claude Code) or `~/.agents/skills/` (Codex; older versions use `~/.codex/skills/`). In Codex, call it with `$hpr-car-modding` or `/skills`.
</details>

## Requirements (not included)
- **Blender 3.6** (the add-ons don't support newer versions).
- **DGIorio's NFS Hot Pursuit Remastered add-ons**: importer, exporter, bundle packer/unpacker, plus the game library they ship with.
- **DGIorio's Criterion modding helpers** (`criterion_modding_helpers.py`): used to build the skeleton/effects/driver and to run the ID pass.
- **Python 3** (with `numpy`) for the bundle scripts.
- For Burnout conversions: DGIorio's Burnout Paradise importer with its library, and your own copy of Burnout Paradise Remastered.
- Your own copy of the game. Stock `VEH_*.BIN` files come from your game's `VEHICLES` folder.

The scripts find the add-ons in Blender 3.6's default add-ons folder. Set `HPR_ADDONS_DIR` if yours is elsewhere. To check everything is in place, ask your AI: *"Run the HPR setup check. My Blender is at C:\path\to\blender.exe"*.

## Your own style
Copy `references/preferences-template.md` to `HPR_PREFERENCES.md` in the folder that holds your car projects and edit it (stats, camera, materials, tyres, lights). Without it, the agent uses the defaults in the template and asks about the rest.

## Not included
No game files, no stock or modded bundles, and no add-ons: point the tools at your own copies.

## Credits
- **Roudler**: project, mods and in-game testing.
- **OpenAI Codex**: Burnout conversion rules (sirens, plate lighting, driver position) and the export normal/UV checks.
- **Claude Code** (Anthropic): skill, build pipeline and scripts.
- **DGIorio**: the Blender add-ons and Criterion modding helpers this skill relies on (not included).

## License
MIT for the scripts and docs in this repository. Need for Speed, Hot Pursuit and Burnout are trademarks of Electronic Arts; this project is unofficial and not affiliated with EA or with DGIorio.
