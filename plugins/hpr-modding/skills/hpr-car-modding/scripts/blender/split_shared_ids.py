"""Give every '.001' twin whose mesh/UVs differ from its base its own ID, so the exporter writes it instead of reusing the base.
Usage: blender -b <build.blend> --python split_shared_ids.py -- [--all] [--save]   (tyres only unless --all)
The exporter cuts Model/Renderable names at the first '.', so a left tyre named <right ID>.001 is exported as the right
tyre and keeps the right tyre's UVs (Ford GT GTE). A true mirror copy with the same UVs may keep sharing (no new Model);
anything else gets a fresh hex ID here (one extra Model/Renderable each - expected, note it in STATUS.md).
Prints SPLIT lines. Run before the ID pass; then compare both sides' tyres in a render and after export."""
import bpy, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hpr_common as H

pos, flags = H.args()
n = 0
for keep, o, is_tyre in H.shared_id_conflicts():
    if not is_tyre and "--all" not in flags: print("SPLIT skip %s (not a tyre; --all splits it too)" % o.name); continue
    old = o.name; o.name = H.new_hex_id(); n += 1
    print('SPLIT %s -> %s (differs from %s)' % (old, o.name, keep.name))
print('SPLIT %d twins given their own ID' % n)
H.save(flags)
