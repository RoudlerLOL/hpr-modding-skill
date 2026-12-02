# Dump every material's HPR custom properties + texture slots to JSON.
# Usage: blender.exe -b <file.blend> --python dump_materials.py -- <out.json>
import bpy, json, sys

out = sys.argv[sys.argv.index("--") + 1]

def conv(v):
    if hasattr(v, "to_dict"):
        return {k: conv(x) for k, x in v.to_dict().items()}
    if hasattr(v, "to_list"):
        return [conv(x) for x in v.to_list()]
    if isinstance(v, (list, tuple)):
        return [conv(x) for x in v]
    if isinstance(v, float):
        return round(v, 5)
    if isinstance(v, (int, str, bool)) or v is None:
        return v
    return str(v)

mats = {}
for m in bpy.data.materials:
    users = sorted({o.name for o in bpy.data.objects if o.type == "MESH" and m.name in [s.name for s in o.data.materials if s]})
    d = {"props": {k: conv(m[k]) for k in m.keys() if not k.startswith("_")}, "textures": {}, "used_by": users[:6]}
    if m.use_nodes and m.node_tree:
        for n in m.node_tree.nodes:
            if n.type == "TEX_IMAGE" and n.image:
                d["textures"][n.label or n.name] = {
                    "image": n.image.name,
                    "shared_library": bool(n.image.get("is_shared_asset", False)),
                    "size": list(n.image.size),
                }
    mats[m.name] = d

with open(out, "w", encoding="utf-8") as f:
    json.dump({"blend": bpy.data.filepath, "materials": mats}, f, indent=1)
print("DUMP OK", len(mats), out)
