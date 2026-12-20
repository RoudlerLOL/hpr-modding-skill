# Tools, paths and running things

## Requirements
| What | Notes |
|---|---|
| **Blender 3.6** (build, audit) + optional **5.1** (import/export) | The original add-ons and this skill's build scripts target 3.6. Blender 5.1 can import and export with the `hpr51` add-on pack (it still uses the game library in the 3.6 add-ons folder); don't save a build in 5.1. Ask the user for the path to `blender.exe` and note it in the car's `STATUS.md`. |
| **DGIorio's HPR add-ons** | `import_nfshpr_models.py` (importer), `export_hpr_models.py` (exporter, `bpy.ops.export_nfshpr.data`), `bundle_packer_unpacker.py` (bundles). They are installed in Blender's add-ons folder. Not included here. |
| **DGIorio's Criterion modding helpers** | `criterion_modding_helpers.py` (v3.2+): builds Skeleton/ControlMesh/Effects/Driver from the game library and runs the ID pass (`create_structure.py`, `finish_and_export.py`). Not included here. |
| **Game library** | Shipped with the add-ons: `<addons>\NeedForSpeedHotPursuit\NFSHPR_Library_PC\` (shared textures in `Texture\`, shaders in `SHADERS\Shader\<id>_<n>.dat`). |
| **Python 3** (any recent) + numpy for some scripts | Bundle scripts run outside Blender: `python -I script.py ...`. They load the packer with a mocked `bpy`. |
| Stock car bundles | `VEH_<slot>_MS/EN/ENCMP.BIN` from the game's `VEHICLES` folder. Copy them out first: game files are locked (byte `0x08` = `0x10`). |

**Add-ons folder:** the scripts use `HPR_ADDONS_DIR` if it is set, otherwise `%APPDATA%\Blender Foundation\Blender\3.6\scripts\addons`. Run `python -I scripts/check_setup.py` once to confirm everything is found.

**Packer API:** `unpack_bundle_hp(bin, outdir, 'hpr', idsname)`, `pack_bundle_hp(ids_path, outdir, name, 'hpr')` (the output has **no** `.BIN` extension: rename it).

**Language file** (colour names): `UI\LANGUAGE\0001.BNDL` in the game (locked; unlock a copy).

**DGIorio tutorials** (MW12 wording, but the same process for HPR; ignore the MW12 shader names and the "not maintained" notice): docs.google.com/document/d/1rbCo7kI9R6x32whL0RI0YT-bmP64-sFcreRaA95BLok, …/1LZ6DyZFypR9UazhVVC0X6T2y39PaFKFziV8-EV9P-o8, …/1Vz9iIKMCYnIFS7giVAUu0WV8m8zIOoiqTzGKOQsXl_Q

## Running things
- Blender headless: `& "<blender.exe>" -b "<file.blend>" --python "<script.py>" -- <args>`
- Bundle scripts outside Blender: `python -I script.py ...`
- **Export** with `scripts/blender/do_export.py` **in the background**. It takes 6–7 min; don't poll.
  - Rename the old `export\` folder first: the exporter fails if the output folder exists.
  - **Never run two exports at once** (they clash converting shared PNGs to DDS).
  - Check for a stale `-b` Blender process (`Get-CimInstance Win32_Process -Filter "Name='blender.exe'"`). A Blender without `-b` is the user's own window: leave it alone.
- PowerShell 5 writes UTF-8 **with a BOM**: read with `utf-8-sig`, or write with `[Text.UTF8Encoding]::new($false)`.
- In a release `.ps1`, don't pipe a step into `Select-Object -First N`: it stops the pipeline and the script exits 255.

## Project layout (one folder per car, ALWAYS in `%USERPROFILE%\Downloads\<Car> project\`)
- `<Car>_as_sent.blend`: copy of the source model. Never edit it.
- `reference_<slot>\`: the slot's stock (or reference) bundles, plus a throwaway import.
- `<Car>_<slot>_build.blend`: current file. `<Car>_<slot>_IDs_as_saved.blend`: the user's ID save. `..._build_as_exported.blend`: exactly what was exported.
- `backups\`, `scripts\`, `renders\`, `textures\build\`, `export\`, `work\`, `stage\`
- `release\` (+ older `release_roundN_<tag>\`)
- `STATUS.md`: current state (template `references/car-status-template.md`)
