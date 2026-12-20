"""Aligned MW12 car -> HPR slot structure (create_structure.py ran first).
Run: blender -b Gallardo_383249_build.blend --python build_gallardo.py -- <aligned.blend> <wheels_pos.json>
MW12 and HPR share the wheel convention (left scale +1, right scale -1 on the same mesh), so one left mesh serves both sides."""
import bpy, bmesh, sys, os, json, collections
from mathutils import Vector, Matrix
sys.path.insert(0, os.environ['HPR_SCRIPTS']); import hpr_common as H
src, wp = sys.argv[sys.argv.index('--')+1:][:2]
def log(*a): print('BUILD', *a)
STEER=((.19,.57),(-.437,-.30),(.56,.90))
with bpy.data.libraries.load(src) as (s,d): d.objects=list(s.objects)
S={o.name:o for o in d.objects if o and o.type=='MESH'}
tmp=bpy.data.collections.new('TMP'); bpy.context.scene.collection.children.link(tmp)
for o in S.values(): tmp.objects.link(o)
bpy.context.view_layer.update()
gcol,wcol=H.sub('_Graphics'),H.sub('_Wheels')
def mat_by(n): return bpy.data.materials[n]
def world(o):
    me=o.data.copy(); me.transform(o.matrix_world); return me
def cut(me,keep):
    bm=bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.index not in keep],context='FACES'); bm.to_mesh(me); bm.free()
def tidy(me):
    used=sorted({p.material_index for p in me.polygons}); mats=[me.materials[i] for i in used]; uniq=list(dict.fromkeys(mats)); ix={i:uniq.index(me.materials[i]) for i in used}; new=[ix[p.material_index] for p in me.polygons]
    me.materials.clear()
    for m in uniq: me.materials.append(m)
    me.polygons.foreach_set('material_index',new)
    for n in ('UV2Map','UV3Map','UV6Map'):
        if n not in me.uv_layers:
            u=me.uv_layers.new(name=n); buf=[0.0]*(len(me.loops)*2); me.uv_layers['UVMap'].data.foreach_get('uv',buf); u.data.foreach_set('uv',buf)
    me.uv_layers.active=me.uv_layers['UVMap']
    for c in list(me.color_attributes): me.color_attributes.remove(c)
    c=me.color_attributes.new('VColor1','BYTE_COLOR','CORNER'); c.data.foreach_set('color',[1.0]*(len(me.loops)*4))
    if 'mw12' in me: del me['mw12']
    me.use_auto_smooth=True; me.update(); assert me.has_custom_normals
def put(me,parent,coll,name):
    me.name=name; ob=bpy.data.objects.new(name,me); ob.vertex_groups.clear()   # MW12 weights: same Sensor_ names, other bones (its Sensor_008 is not HPR's steering bone)
    coll.objects.link(ob); ob.parent=parent; ob.matrix_parent_inverse=Matrix.Identity(4); ob.matrix_basis=Matrix.Identity(4)
    v=[x.co for x in me.vertices]; lo=Vector([min(p[i] for p in v) for i in range(3)]); hi=Vector([max(p[i] for p in v) for i in range(3)])
    ob['renderable_index']=0; ob['is_shared_asset']=False; ob['flags0']=0; ob['flags1']=-1; ob['object_center']=list((lo+hi)/2); ob['object_radius']=(hi-lo).length/2; return ob
def one(e): e['renderable_indices']=[255 if x==255 else 0 for x in e['renderable_indices']]
# ---- body
me=world(S['Body']); bm=bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); seen=set(); steer=set()
for f in bm.faces:
    if f.index in seen: continue
    st=[f]; seen.add(f.index); g=[]
    while st:
        x=st.pop(); g.append(x)
        for e in x.edges:
            for y in e.link_faces:
                if y.index not in seen: seen.add(y.index); st.append(y)
    vs=[v.co for x in g for v in x.verts]
    if all(STEER[i][0]<min(p[i] for p in vs) and max(p[i] for p in vs)<STEER[i][1] for i in range(3)): steer|={x.index for x in g}
bm.free(); names=[m.name if m else '' for m in me.materials]
def new_from(n):      # the only extra material: the steering wheel, same texture as the cabin
    if n!='SteeringWheel': return bpy.data.materials.new(n)      # lamp glass: the preset brings everything
    m=mat_by('Interior').copy(); m.name=n; return m
def setm(n):
    if n not in names: me.materials.append(mat_by(n) if n in bpy.data.materials else new_from(n)); names.append(n)
    return names.index(n)
tb=mat_by('Reverse').copy(); tb.name='ThirdBrake'
c=collections.Counter(); drop=set(); stripe=set()
for p in me.polygons:
    n=names[p.material_index]; q=p.center
    if n=='InnerGlass': drop.add(p.index); c['inner glass dropped']+=1
    elif n=='CabinGlass' and (q.y<-1.25 or q.y>1.2): p.material_index=setm('HeadlightGlass'); c['lamp glass']+=1
    elif n=='Reverse' and q.z>.95: p.material_index=setm('ThirdBrake'); c['third brake']+=1
    elif n=='Stripe': stripe.add(p.index)
    if p.index in steer and n=='Interior': p.material_index=setm('SteeringWheel')
log(dict(c),'steering faces',len(steer),'stripe faces',len(stripe))
parts=sorted([e for e in gcol.objects if e.type=='EMPTY'],key=lambda e:e['object_index']); assert len(parts)==2
sw=me.copy(); cut(sw,steer); dec=me.copy(); cut(dec,stripe)
for p in me.polygons:
    if p.index in stripe: p.material_index=setm('Paint')          # real paint under the stripes
cut(me,{p.index for p in me.polygons}-steer-drop)
dec.calc_normals_split(); nv={}
for l in dec.loops: nv[l.vertex_index]=l.normal.copy()
for v in dec.vertices: v.co+=nv.get(v.index,v.normal)*.0015
a,b=[bpy.data.objects.new(n,m) for n,m in (('a',me),('b',dec))]
for o in (a,b): tmp.objects.link(o)
with bpy.context.temp_override(active_object=a,object=a,selected_objects=[a,b],selected_editable_objects=[a,b]): bpy.ops.object.join()
me=a.data; bpy.data.objects.remove(a)
for m,e in ((me,parts[0]),(sw,parts[1])):
    m.transform(e.matrix_world.inverted()); tidy(m); ob=put(m,e,gcol,H.new_hex_id()); one(e); open(os.path.join(os.path.dirname(wp),'steer.txt'),'w').write(ob.name) if e['object_index']==1 else None; log(ob.name,'part',e['object_index'],len(m.polygons),'faces',len(m.vertices),'verts',[x.name for x in m.materials],'custom normals',m.has_custom_normals)
# ---- wheels
pos=json.load(open(wp))['wheel_centres']; PART={1:'Rim',2:'Disc',3:'Caliper'}
for ax in ('front','rear'):
    L,R=Vector(pos[ax+'left']),Vector(pos[ax+'right']); cx=(abs(L.x)+abs(R.x))/2; cy=(L.y+R.y)/2; cz=(L.z+R.z)/2
    es={pl:sorted([e for e in wcol.objects if e.get('placement')==ax+pl],key=lambda e:e['object_index']) for pl in('right','left')}
    cz=es['left'][0].matrix_world.translation.z   # stock wheel height: the stock tyre keeps touching the ground
    for pl,sg in (('right',-1),('left',1)):
        for e in es[pl]: e.location=(sg*cx,cy,cz)
    bpy.context.view_layer.update()
    for k in (1,2,3):
        r,l=es['right'][k],es['left'][k]; m=world(S['%s_%sleft'%(PART[k],ax)]); m.transform(Matrix.Translation(-L))
        rl=l.matrix_world.to_3x3(); rr=r.matrix_world.to_3x3(); mir=Matrix.Diagonal((-1,1,1)); dif=max(abs(x) for row in (rl.inverted()-rr.inverted()@mir) for x in row)
        assert dif<1e-4,('left/right empties are not mirror twins',dif)
        m.transform(rl.inverted().to_4x4()); tidy(m)
        assert r['spinnable']==(k!=3); n=H.new_hex_id(); o=put(m,r,wcol,n); o2=put(m,l,wcol,n+'.001')
        for e in (r,l): one(e)
        log(ax,PART[k],'empty',r.name,l.name,'scale',[round(x) for x in r.scale],len(m.polygons),[x.name for x in m.materials],'x',round(min(v.co.x for v in m.vertices),3),round(max(v.co.x for v in m.vertices),3))
    log(ax,'centre',[round(x,4) for x in (cx,cy,cz)])
for o in list(tmp.objects): bpy.data.objects.remove(o,do_unlink=True)
bpy.data.collections.remove(tmp)
for _ in range(4): bpy.data.orphans_purge(do_local_ids=True,do_linked_ids=True,do_recursive=True)
bpy.ops.wm.save_mainfile(); log('saved')
