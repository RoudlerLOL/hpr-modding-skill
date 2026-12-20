"""Part 1 IS the steering wheel here: every vertex on the steering bone (run after skin_build.py, before place_driver.py)."""
import bpy, sys, os; sys.path.insert(0, os.environ['HPR_SCRIPTS']); import hpr_common as H
o=next(c for e in H.sub('_Graphics').objects if e.type=='EMPTY' and e['object_index']==1 for c in e.children); b='Sensor_008'
v=list(range(len(o.data.vertices)))
for g in o.vertex_groups:
    if g.name!=b: g.remove(v)
(o.vertex_groups.get(b) or o.vertex_groups.new(name=b)).add(v,1.0,'REPLACE'); print('STEERPART',o.name,len(v),'verts ->',b); bpy.ops.wm.save_mainfile()
