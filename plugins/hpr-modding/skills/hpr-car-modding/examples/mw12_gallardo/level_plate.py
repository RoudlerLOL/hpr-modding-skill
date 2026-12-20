"""make_plate.py follows ONE body facet: on a curved bumper the plate ends up yawed. Turn it straight and keep 1.5 mm clear of the body."""
import bpy, sys, os, math; sys.path.insert(0, os.environ['HPR_SCRIPTS']); import hpr_common as H
from mathutils import Vector, Matrix
H.load_tags(); b=H.body_mesh(); me=b.data; mw=b.matrix_world; inv=mw.inverted()
pi={i for i,m in enumerate(me.materials) if m.get('hpr_preset')=='plate_stock'}; fs=[p for p in me.polygons if p.material_index in pi]; vi=sorted({v for p in fs for v in p.vertices})
n=sum(((mw.to_3x3()@p.normal)*p.area for p in fs),Vector()).normalized(); P={i:mw@me.vertices[i].co for i in vi}; c=sum(P.values(),Vector())/len(P)
P0=dict(P); c0=c.copy(); c.x=0
def ray(x,z):
    for k in range(6):
        ok,l,_,fi,ob,_m=bpy.context.scene.ray_cast(dg,Vector((x,c.y+.06-.0,z)) if k==0 else st,Vector((0,-1,0)),distance=.12)
        if not ok: return None
        if ob.name==b.name and me.polygons[fi].material_index in pi: st=l+Vector((0,-.0003,0)); continue
        return l.y
dg=bpy.context.evaluated_depsgraph_get(); y0,y1=ray(0,c.z-.05),ray(0,c.z+.05); pitch=math.atan2(y1-y0,.1)       # the bumper's own slope at the centre line
want=Vector((0,math.cos(pitch),-math.sin(pitch))); R=n.rotation_difference(want).to_matrix().to_4x4(); P={i:c+R@(p-c0) for i,p in P0.items()}
for i,p in P.items(): me.vertices[i].co=inv@(p+Vector((0,.3,0)))    # out of the way while measuring
me.update(); bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); need=-9
nn=R.to_3x3()@n; best=None
for mm in range(-4,15):                      # height at which the straight plate sits closest to the body (shelves push it out)
    dz=mm/1000; xs=[p.x for p in P.values()]; zs=[p.z+dz for p in P.values()]; need=-9; miss=0
    for a in range(13):
        for k in range(11):
            x=min(xs)+(max(xs)-min(xs))*a/12; z=min(zs)+(max(zs)-min(zs))*k/10; y=c.y-(nn.x*(x-c.x)+nn.z*(z-c.z-dz))/nn.y
            ok,l,*_=bpy.context.scene.ray_cast(dg,Vector((x,c.y+.06,z)),Vector((0,-1,0)),distance=.12)
            if ok: need=max(need,l.y-y+.0012)
            else: miss+=1
    if not miss and (best is None or (round(need,4),abs(mm))<(round(best[0],4),abs(best[1]*1000))): best=(need,dz)
need,dz=best; print('PLATELEVEL height %+.0f mm'%(dz*1000))
for i,p in P.items(): me.vertices[i].co=inv@(p+Vector((0,need,dz)))
me.update(); print('PLATELEVEL yaw removed %.2f deg, pitch now %.2f deg, moved %.1f mm'%(math.degrees(math.atan2(n.x,n.y)),math.degrees(pitch),need*1000)); bpy.ops.wm.save_mainfile()
