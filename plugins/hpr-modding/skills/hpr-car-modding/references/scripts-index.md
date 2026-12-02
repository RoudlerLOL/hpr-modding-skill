# Script index

All paths are relative to this skill's folder. **Copy a script into the car's `scripts\` folder before changing it.** Each script's first docstring/comment line gives its usage: read that line only, not the whole file.

Blender scripts: `& "<blender.exe>" -b <file.blend> --python <script> -- <args>`. Bundle scripts: `python -I <script> <args>`.
Setup check: `python -I scripts/check_setup.py`.

## Identify parts on the source model (Blender, read-only)
| Script | What |
|---|---|
| `scripts/blender/classify_wheels.py -- <out.json> [--axles fy,fz,ry,rz] [--render <prefix>]` | Splits every wheel into tyre / rim / disc / caliper / decal per island, with a false-colour check render per axle |
| `scripts/blender/classify_lamps.py -- <out.json> [--materials a,b] [--render <prefix>] [--all-sides]` | Numbers every lamp island and suggests role + channel + preset (head, DRL, tail/brake, third brake, reverse, indicator, housing, glass). Front/rear renders with numbers. |
| `scripts/blender/inspect_src.py`, `render_src.py <prefix> asis\|novc\|false` | Source model overview and false-colour renders |
| `scripts/blender/lamp_false.py`, `islands.py` | Lamp islands false-colour + legend; mesh islands → JSON |

## Reference import and build (Blender)
| Script | What |
|---|---|
| `scripts/blender/bl_import.py -- <MS.BIN> <out.blend>` | Throwaway import of a bundle |
| `scripts/blender/dump_hpr.py`, `summ.py` | Compact dump of an imported HPR blend → file |
| `scripts/blender/effects_dump.py` + `scripts/bundle/efx_cmp.py` | Effects roots/copies; compare two dumps |
| `scripts/blender/dump_materials.py -- <out.json>` | Every material's HPR props + textures → JSON |
| `scripts/blender/apply_preset.py -- list` / `-- <role> <mat>... [--save]` | Copy tuned reference values (`references/materials/presets.json`) onto materials |
| `examples/build_gt1.py` | A complete build script from a finished mod: the template for `build_<car>.py` |
| `scripts/blender/validate.py` | Pre-ID / pre-export check of what the exporter rejects |
| `scripts/blender/facing.py`, `caliper_cull_view.py` | Wheel/caliper facing; culled caliper render |
| `scripts/blender/coplanar.py` | Coplanar duplicate faces (lights, decals) |
| `scripts/blender/probe_mirror_mats.py` | Face vs mirror twin: material/normal mismatches (one-sided lamp faults) |
| `scripts/blender/render_build.py <outdir> <tag> eevee\|cull [views]` | EEVEE check renders of the build |
| `scripts/blender/fix_gt1_postid.py`, `fix_tvr_steerbone.py` | **After every ID save:** steering bone back + library texture names un-reversed. Examples from two cars: adapt the bone name and any car-specific step. |
| `scripts/blender/fix7.py` | Sync the preview glow nodes to the light channel colours |
| `scripts/blender/do_export.py -- <outdir>` | Export (background, 6–7 min; rename the old `export\` first) |

## Bundles (python -I)
| Script | What |
|---|---|
| `scripts/bundle/unpack_hp.py <bin> <outdir>`, `unpack_any.py` | Unpack a bundle copy (unlocks it) |
| `scripts/bundle/pack.py <unpacked> <out_dir> <VEH_slot_MS>` | Repack |
| `scripts/bundle/cmp_bundles.py`, `diff_bundles.py` | Compare two bundles per resource type / per file |
| `scripts/bundle/gi_types.py <A> <B>`, `gitype.py <dir> <id>` | GenesysInstance types side by side / one GI's type |
| `scripts/bundle/xref.py <dir> <ID>` | Which files reference an ID |
| `scripts/bundle/engines2.py <unpacked>` | Read engine values (torque, revs, top speed) |
| `scripts/bundle/buff2.py <ms_bin> <outdir> <name> <engine_gi> <torque_scale> [top]` | Scale torque / set top speed |
| `scripts/bundle/gear_cap.py`, `topspeed_scan.py` | Gearbox top-speed cap; aero field = engine top speed |
| `scripts/bundle/swap_one1_cams.py <MS.BIN> <camera_gi_dir> <out_dir>` | Put another car's chase camera GIs into this car's own camera GIs |
| `scripts/bundle/paint_tool.py list\|apply` | Every normal colour change (`references/paint.md`) |
| `scripts/bundle/lang_rename.py` | Rename one UI string in the language file (same or shorter length) |
| `scripts/bundle/check_chiron.py` | Release checks (effects, missing IDs, Model layouts, entry counts): adapt it per car |
| `scripts/bundle/port_ms_en.py`, `port_ms_only.py` | Port a car to another slot |
| `scripts/bundle/port_snd_any.py`, `fix_voc.py` | Sound port to a slot; stock vocabulary |
| `examples/release_chiron.ps1` + `chiron_post.py` | Release template with the Veyron wing rig (`wing2`, `cgtlogic`), Apollo handling, palette |
| `examples/release_gt1.ps1` + `gt1_post.py` | Release template (accurate stats only, livery car) |
| `examples/regera_post.py` | CGT wing rig, `gear1` one-gear box, `palette9` (more colours than the slot has) |
