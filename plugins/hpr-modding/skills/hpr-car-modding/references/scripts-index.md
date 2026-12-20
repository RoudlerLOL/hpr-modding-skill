# Script index

All paths are relative to this skill's folder. **Copy a script into the car's `scripts\` folder before changing it.** Each script's first docstring/comment line gives its usage: read that line only, not the whole file.

Blender scripts: `& "<blender.exe>" -b <file.blend> --python <script> -- <args>`. Bundle scripts: `python -I <script> <args>`.
Setup check: `python -I scripts/check_setup.py`.

## The pipeline tools (SKILL.md runs them in order)
| Script | What |
|---|---|
| `scripts/blender/align_to_wheelbase.py -- --reference <ref> [--align rear\|front] [--out work\wheels_pos.json] --save` | Moves the model so one axle sits ON the stock axle (wheelbase kept); writes the wheel-empty positions |
| `scripts/blender/create_structure.py -- --slot <slot> --reference <ref> --save` | VEH_<slot>_MS + Graphics/Wheels empties (stock values) + Skeleton/ControlMesh/Effects/Driver via the Criterion helpers |
| `scripts/blender/split_badge_panels.py -- [--into <trim material>] [--min-area 0.05] --save` | Body panels wrongly on the badge material (mirror-shiny bumper) -> the car's gloss black trim; badges untouched |
| `scripts/blender/classify_glass.py -- [--render <prefix>] [--assign] --save` | Every glass panel -> windscreen / side / rear window / headlight / engine-bay / red tail / reflector; --assign gives each its own material |
| `scripts/blender/make_badges.py -- [<materials>] --save` | Badges, lettering, decals as transparent cut-outs (never squares) + the right shader |
| `scripts/blender/apply_preset.py -- suggest` / `map <map.json>` / `<role> <mat>...` | Real Huracan/Chiron materials (values + node names) on the car's own textures; lamp lightmaps; white AO; hex names |
| `scripts/blender/find_mirrors.py -- --assign --save` | Side-mirror glass onto the mirror preset |
| `scripts/blender/make_tyre_blur.py -- [<tyre materials>] [--axis u\|v] --save` | Own tyres: blur texture made from the tyre's own texture + a generated HPR normal (and its blur) if it has none |
| `scripts/blender/fit_stock_tyres.py -- --reference <ref> [--outer-mm F,R] --save` | Stock tyres (all LODs) centred on each rim, bead 10 mm under the lip |
| `scripts/blender/make_plate.py -- --reference <ref> [--at x,y,z --normal x,y,z] [--no-plate] --save` | Source plates out; the STOCK plate in, snapped to the body (1.5 mm), lit with the headlights |
| `scripts/blender/prepare_textures.py -- --save` | Power-of-two PNGs with hex IDs in texturesuild; normal maps out of colour slots |
| `scripts/blender/transfer_normals.py -- <Car>_aligned.blend --save` | Source shading onto the body (fixes streaky paint); refuses if not lined up |
| `scripts/blender/skin_build.py -- [--steer <names> \| --steer-box x0,y0,z0,x1,y1,z1] [--render <prefix>] --save` | Every vertex weighted; steering wheel on the steering bone |
| `scripts/blender/place_driver.py -- --reference <ref> --save` | Steering bone on the wheel centre; driver = stock driver moved with the wheel |
| `scripts/blender/effects_tool.py -- list` / `hide\|unhide\|delete\|duplicate --id/--root/--kind ... --save` | Effects on request (glows off, boost duplicated, ...) |
| `scripts/blender/restore_uvs.py -- <source.blend> [--lamps\|--materials a,b\|--all] [--offset x,y,z] --save` | Source UVs back on faces whose texture shows as one flat colour |
| `scripts/blender/find_exhaust.py -- --reference <ref> --assign --save` | Exhaust tips (at the exhaust effects) onto the stock car's exhaust values |
| `scripts/bundle/performance.py show <MS.BIN>` / `set <MS.BIN> <out> [--power-to-weight N S\|--torque-scale x] [--redline] [--top] [--handling-from]` | Acceleration, redline, top speed (engine + aero + gearbox cap), handling copy |
| `scripts/blender/tidy_materials.py -- --save` | Drops unused slots, merges identical materials (material count) |
| `scripts/blender/fix_uv_layers.py -- --save` | Exactly UVMap/UV2Map/UV3Map/UV6Map (removed by name); UV3/UV6 = UVMap. Other names zero the UVs in game |
| `unify_uv_tiles.py` | moves faces by whole tiles so shared vertices agree (the exporter keeps one UV per vertex; else tiled carbon is scrambled in game). `-- --save` |
| `scripts/blender/fix_wheel_winding.py -- --save` | Right wheel meshes wound like their left twins (else tyres show their inside) |
| `scripts/blender/split_shared_ids.py -- [--all] --save` | Own ID for a `.001` twin whose local mesh/UVs differ (tyres; `--all` also rims/discs) - the exporter otherwise writes only the base mesh |
| `scripts/blender/check_export.py` | Exporter probe: the UV channels the real exporter writes per textured material (run by finish_and_export) |
| `scripts/blender/render_check.py -- <prefix> [--close]` | EEVEE check renders (4 sides; --close: rear/front lamps, side glass + badges, plate). Render the source too and compare |
| `scripts/blender/audit_build.py -- --reference <ref>` | **The gate**: AUDIT PASS or FAIL lines naming the fix |
| `scripts/blender/finish_and_export.py -- --reference <ref>` | Audit -> Criterion ID pass -> post-ID fixes -> audit -> export (background) |
| `scripts/blender/post_id_fix.py -- --reference <ref> --save` | After a manual ID pass: reversed library names, steering bone, driver |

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
| `scripts/burnout/batch_cars.py <out_root> <stock folder> <slot>:<car>[:racer] ...` | Whole Burnout Paradise -> HPR conversion; the other scripts in that folder are its steps and fixes (`references/burnout-conversion.md`) |
| `scripts/blender/export_corners.py` | Used by audit_build.py: finds normals and UVs the exporter would drop at shared vertices |
| `scripts/mw12/extract_library.py <zip> <out> <regex>` | Take only the needed files out of the MW12 library zip |
| `scripts/mw12/import_mw12.py <BNDL> <out.blend> <add-on zip> <library>` | Import an MW12 car without installing the add-on (`references/mw12-conversion.md`) |
| `examples/mw12_gallardo/` | MW12 Gallardo -> 383249: source prep, build, plate levelling, tyre IDs, whole pipeline |
