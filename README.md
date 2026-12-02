# HPR car modding skill for Claude Code

A Claude Code plugin that teaches Claude how to mod cars into **Need for Speed Hot Pursuit Remastered** with DGIorio's Blender 3.6 add-ons. It packages the working knowledge from a series of finished mods (Chiron Super Sport, Regera, 600LT, Agera R, F1 GTR, TVR Cerbera, 911 GT1 and more): the pipeline, the rules that keep the game from crashing, tuned material values, and the scripts.

## What it does
- **Builds** a source `.blend` car into an HPR slot: placement, materials, wheels, lamps, glass, plate, steering wheel, moving wing.
- **Splits wheels** into tyre / rim / disc / caliper / decal (`classify_wheels.py`, with a false-colour check render).
- **Tells the lights apart**: headlight, DRL, tail/brake, third brake, reverse, indicator, housing and lamp glass, with the right HPR light channel for each. It also spots clear lamps behind red glass (`classify_lamps.py`, with numbered front and rear renders).
- **Tuned materials**: full HPR values from a Huracán Performante and a Chiron Super Sport mod, as per-part presets (windscreen, matte trim, red tail glass, lit lamps, rims, discs, calipers, tyres…) applied with `apply_preset.py`.
- **Bundle tools**: unpack/pack, compare, engine stats and torque scaling, gearbox top-speed cap, chase-camera swap, paint and palette editing, sound ports, slot porting, release checks.
- **Keeps sessions cheap**: Claude reads a short `SKILL.md` plus your car's `STATUS.md`, and opens a reference file only when the task needs it.

## Install
In Claude Code:
```
/plugin marketplace add RoudlerLOL/hpr-modding-skill
/plugin install hpr-modding@hpr-modding-skill
```
Then start a new session in your car's project folder. The skill loads when you talk about HPR modding. You can also call it directly with `/hpr-car-modding`.

## Requirements (not included)
- **Blender 3.6** (the add-ons don't support newer versions).
- **DGIorio's NFS Hot Pursuit Remastered add-ons**: importer, exporter, bundle packer/unpacker, plus the game library they ship with.
- **Python 3** (with `numpy`) for the bundle scripts.
- Your own copy of the game. Stock `VEH_*.BIN` files come from your game's `VEHICLES` folder.

The scripts find the add-ons in Blender 3.6's default add-ons folder. Set `HPR_ADDONS_DIR` if yours is elsewhere. Check your setup with:
```
python -I plugins/hpr-modding/skills/hpr-car-modding/scripts/check_setup.py "C:\path\to\blender.exe"
```

## Your own style
Copy `references/preferences-template.md` to `HPR_PREFERENCES.md` in the folder that holds your car projects and edit it (stats, camera, materials, tyres, lights). Without it, Claude uses the defaults in the template and asks about the rest.

## Not included
No game files, no stock or modded bundles, and no add-ons: point the tools at your own copies.

## License
MIT for the scripts and docs in this repository. Need for Speed and Hot Pursuit are trademarks of Electronic Arts; this project is unofficial and not affiliated with EA or with DGIorio.
