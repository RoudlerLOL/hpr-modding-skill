# HPR car modding skill for Claude Code and Codex

An agent skill for **Claude Code** and **OpenAI Codex** that teaches the AI how to mod cars into **Need for Speed Hot Pursuit Remastered** with DGIorio's Blender 3.6 add-ons. It packages the working knowledge from a series of finished mods (Chiron Super Sport, Regera, 600LT, Agera R, F1 GTR, TVR Cerbera, 911 GT1 and more): the pipeline, the rules that keep the game from crashing, tuned material values, and the scripts.

## What it does
- **Builds** a source `.blend` car into an HPR slot: placement, materials, wheels, lamps, glass, plate, steering wheel, moving wing.
- **Splits wheels** into tyre / rim / disc / caliper / decal (`classify_wheels.py`, with a false-colour check render).
- **Tells the lights apart**: headlight, DRL, tail/brake, third brake, reverse, indicator, housing and lamp glass, with the right HPR light channel for each. It also spots clear lamps behind red glass (`classify_lamps.py`, with numbered front and rear renders).
- **Tuned materials**: full HPR values from a Huracán Performante and a Chiron Super Sport mod, as per-part presets (windscreen, matte trim, red tail glass, lit lamps, rims, discs, calipers, tyres…) applied with `apply_preset.py`.
- **Bundle tools**: unpack/pack, compare, engine stats and torque scaling, gearbox top-speed cap, chase-camera swap, paint and palette editing, sound ports, slot porting, release checks.
- **Keeps sessions cheap**: the agent reads a short `SKILL.md` plus your car's `STATUS.md`, and opens a reference file only when the task needs it.

## Install

### Claude Code
```
/plugin marketplace add RoudlerLOL/hpr-modding-skill
/plugin install hpr-modding@hpr-modding-skill
```
Then start a new session in your car's project folder. The skill loads when you talk about HPR modding. You can also call it directly with `/hpr-car-modding`.

### OpenAI Codex
Codex uses the same skill format. Copy the skill folder into your Codex skills folder (PowerShell):
```powershell
git clone https://github.com/RoudlerLOL/hpr-modding-skill "$HOME\hpr-modding-skill"
```
```powershell
New-Item -ItemType Directory -Force "$HOME\.agents\skills" | Out-Null; Copy-Item -Recurse -Force "$HOME\hpr-modding-skill\plugins\hpr-modding\skills\hpr-car-modding" "$HOME\.agents\skills\"
```
Restart Codex, then type `$hpr-car-modding` or pick it from `/skills`. Codex also uses it on its own when you talk about HPR modding. Older Codex versions read `~/.codex/skills` instead of `~/.agents/skills`: copy it there if it doesn't show up. To update later, `git pull` in the clone and copy the folder again.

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
Copy `references/preferences-template.md` to `HPR_PREFERENCES.md` in the folder that holds your car projects and edit it (stats, camera, materials, tyres, lights). Without it, the agent uses the defaults in the template and asks about the rest.

## Not included
No game files, no stock or modded bundles, and no add-ons: point the tools at your own copies.

## License
MIT for the scripts and docs in this repository. Need for Speed and Hot Pursuit are trademarks of Electronic Arts; this project is unofficial and not affiliated with EA or with DGIorio.
