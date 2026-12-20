#!/bin/bash
# full rebuild up to the audit (stops at the first script error)
P="$HOME/Downloads/Gallardo Performante Spyder project"; W=$(cygpath -m "$P"); B="${HPR_BLENDER:-$HOME/Downloads/Blender 3.6/blender.exe}"; export HPR_SCRIPTS=$(cygpath -m ~/.claude/skills/hpr-car-modding/scripts/blender)
F="$W/Gallardo_383249_build.blend"; REF="$W/reference_383249/ref_383249.blend"; L="$P/work/log"; mkdir -p "$L"; n=0
run(){ local s=$1; shift; n=$((n+1)); local f="$L/$(printf %02d $n)_$(basename "$s" .py).txt"; [[ $s == */* ]] || s="$HPR_SCRIPTS/$s"; "$B" -b "$F" --python-exit-code 9 --python "$s" -- "$@" > "$f" 2>&1; local c=$?; echo "== $(basename "$f") exit $c"; grep -aE "^(ERR|GUARD|WARN )|Traceback|Error:" "$f" | head -8; [ $c = 0 ] || { tail -5 "$f"; exit 1; }; }
"$B" -b --factory-startup --python-expr "import bpy; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.wm.save_as_mainfile(filepath=r'$F')" > /dev/null 2>&1
run create_structure.py --slot 383249 --reference "$REF" --save
run "$W/scripts/build_gallardo.py" "$W/Gallardo_aligned.blend" "$W/work/wheels_pos.json"
run apply_preset.py map "$W/work/map.json" --save
run classify_glass.py --out "$W/work/glass_build.json" --assign --save
run find_mirrors.py --assign --save
run find_exhaust.py --reference "$REF" --assign --save
run fit_stock_tyres.py --reference "$REF" --save
run "$W/scripts/share_tyre_ids.py"
run fix_wheel_winding.py --save
run make_plate.py --reference "$REF" --save
run "$W/scripts/level_plate.py"
run prepare_textures.py --save
run unify_uv_tiles.py --save
run fix_uv_layers.py --save
run skin_build.py --save
run "$W/scripts/steer_part.py"
run place_driver.py --reference "$REF" --save
run tidy_materials.py --save
V="${1:-v2}"; mkdir -p "$P/renders/$V"
"$B" -b "$F" --python "$HPR_SCRIPTS/audit_build.py" -- --reference "$REF" > "$L/99_audit.txt" 2>&1 &
"$B" -b "$F" --python "$HPR_SCRIPTS/render_check.py" -- "$W/renders/$V/c" --close > "$L/98_render.txt" 2>&1 &
wait; grep -aE "^(FAIL|WARN|AUDIT|Trace)|Error:" "$L/99_audit.txt" | cut -c1-330
