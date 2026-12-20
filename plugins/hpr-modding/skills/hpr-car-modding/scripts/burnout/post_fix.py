"""blender -b car.blend --python post_fix.py : window glass must be see-through (mGlassControls.w >= .1). Saves."""
import bpy
for m in bpy.data.materials:
    if m.users and str(m.get('shader_type', '')).startswith('Vehicle_Glass_Emissive_Coloured_Singlesided'):
        g = list(m.get('mGlassControls', [0.05, 0.4, 3.0, 0.0]))
        if g[3] < 0.1: m['mGlassControls'] = [0.05, 0.4, 3.0, 0.25]; m['mGlassColour'] = [0.0, 0.003, 0.004, 1.0]; print('POST glass', m.name, g, '-> w .25')
bpy.ops.wm.save_mainfile()
