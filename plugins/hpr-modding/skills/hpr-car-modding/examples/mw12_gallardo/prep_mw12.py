"""MW12 import -> clean source car: LOD0 only, flattened, human material names, plain Principled materials with PNG textures.
Run: blender -b work/mw12_import.blend --python prep_mw12.py -- <out.blend> <texdir>"""
import bpy, bmesh, sys, os, collections, numpy as np
from mathutils import Vector, Matrix
out, texdir = sys.argv[sys.argv.index('--')+1:][:2]
def log(*a): print('PREP', *a)
def px(name):
    im=bpy.data.images[name]; w,h=im.size; a=np.empty(w*h*4,'f4'); im.pixels.foreach_get(a); return a.reshape(h,w,4).copy()
def rs(a,h,w): return a[(np.arange(h)*a.shape[0]//h)][:,(np.arange(w)*a.shape[1]//w)]
def png(name,a,colour=True):
    h,w=a.shape[:2]; im=bpy.data.images.new(name,w,h,alpha=True); im.colorspace_settings.name='sRGB' if colour else 'Non-Color'
    im.alpha_mode='CHANNEL_PACKED'; im.pixels.foreach_set(np.clip(a,0,1).astype('f4').ravel()); im.filepath_raw=os.path.join(texdir,name+'.png'); im.file_format='PNG'; im.save(); return im
opaque=lambda a:np.concatenate([a[...,:3],np.ones(a.shape[:2]+(1,),'f4')],2)
T={}
for n,src in (('interior','F4_30_0E_00'),('chassis','D6_26_04_00'),('engine','4C_47_0B_00'),('carbon','3A_8D_0D_00'),('grille','50_69_15_00'),('rim','87_3F_0D_00'),('disc','27_53_0F_00')): T[n]=png('gal_'+n,opaque(px(src)))
for n,src in (('interior','F5_30_0E_00'),('chassis','D7_26_04_00'),('engine','4D_47_0B_00'),('grille','51_69_15_00'),('rim','89_3F_0D_00'),('caliper','21_53_0F_00'),('lamps','80_6E_0D_00')): T[n+'_n']=png('gal_'+n+'_n',opaque(px(src)),False)
# MW12 darkens the wheel arches and floor with vertex colours; HPR vertex colours are always white -> into the texture
u=px('D6_26_04_00'); u[...,:3]*=.35; T['under']=png('gal_under',opaque(u))
# stripes: everything that is not the purple body colour; anti-aliased purple pixels removed too
s=px('DF_04_0A_00'); body=px('F7_30_0E_00'); bc=np.median(body.reshape(-1,4),0)[:3]; d=np.abs(s[...,:3]-bc).max(2); log('body colour (livery)',bc.round(3))
purple=(s[...,2]>s[...,1]+.2)&(s[...,0]>s[...,1]+.1); a=((d>.25)&~purple).astype('f4'); st=s.copy(); st[...,3]=a; fill=np.where(a[...,None]>0,s[...,:3],np.array([.04,.04,.045])); st[...,:3]=fill; T['stripe']=png('gal_stripe',st); log('stripe texture opaque share',a.mean().round(3))
# badges: the metal/gold colour is in the specular map in MW12 -> one colour texture
di=px('04_04_0A_00'); sp=rs(px('06_04_0A_00'),512,512); m=np.maximum(di,sp); m[...,3]=di[...,3]; T['badge']=png('gal_badge',m)
# lamps: MW12 has no lamp colour texture (dark plastic + specular mask + light mask) -> build one
L=px('7F_6E_0D_00'); S=rs(px('81_6E_0D_00'),256,512); lum=S[...,:3].mean(2); base=.05+.30*lum[...,None]*np.ones(3)
red=np.maximum(L[...,0],L[...,3]); grn=L[...,1]
hot=lambda v:np.clip(v*1.6,0,1)[...,None]
head=base*(1-hot(grn))+hot(grn)*np.array([1,1,1]); tail=np.array([.10,.004,.004])*(1-hot(red))+hot(red)*np.array([1,.05,.03])
mk=lambda c:np.concatenate([c,np.ones(c.shape[:2]+(1,))],2)
T['lamps_head']=png('gal_lamps_head',mk(head)); T['lamps_tail']=png('gal_lamps_tail',mk(tail)); T['lamps_off']=png('gal_lamps_off',mk(base*.8))
T['projector']=png('gal_projector',opaque(np.clip(px('79_6E_0D_00')*1.0,0,1)))
# ---- materials
M={}
def mat(name,col=(.5,.5,.5),tex=None,nrm=None,rough=.5,metal=0,alpha=None,cut=False):
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*col,1); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal; m.diffuse_color=(*col,1)
    if tex:
        t=nt.nodes.new('ShaderNodeTexImage'); t.image=T[tex]; nt.links.new(t.outputs[0],b.inputs['Base Color'])
        if cut: nt.links.new(t.outputs[1],b.inputs['Alpha']); m.blend_method='CLIP'
    if nrm:
        t=nt.nodes.new('ShaderNodeTexImage'); t.image=T[nrm]; n=nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(t.outputs[0],n.inputs['Color']); nt.links.new(n.outputs[0],b.inputs['Normal'])
    if alpha is not None: b.inputs['Alpha'].default_value=alpha; m.blend_method='BLEND'; m.diffuse_color=(*col,alpha)
    M[name]=m; return m
mat('Paint',tuple(float(x) for x in (.2,0,.6)),rough=.25); mat('BlackTrim',(.022,.022,.022),rough=.7); mat('Interior',tex='interior',nrm='interior_n'); mat('SteeringWheel',tex='interior',nrm='interior_n')
mat('Carbon',tex='carbon',rough=.3); mat('Underside',tex='under',nrm='chassis_n'); mat('EngineBay',tex='chassis',nrm='chassis_n'); mat('Engine',tex='engine',nrm='engine_n')
mat('Badges',tex='badge',cut=True); mat('Stripe',tex='stripe',cut=True); mat('Grille',tex='grille',nrm='grille_n'); mat('MirrorGlass',(.6,.6,.6),rough=.02,metal=1)
mat('CabinGlass',(.05,.05,.05),alpha=.3,rough=.05); mat('HeadlightGlass',(.8,.8,.8),alpha=.15,rough=.05); mat('RedTailGlass',(.4,.01,.01),alpha=.4,rough=.1)
mat('HeadLamps',tex='lamps_head'); mat('TailLamps',tex='lamps_tail'); mat('LampHousing',tex='lamps_off'); mat('Projector',tex='projector'); mat('Reverse',(.85,.85,.85)); mat('Reflector',(.34,.057,.004)); mat('LicencePlate',(.8,.8,.7))
mat('Tyre',(.02,.02,.02)); mat('Rim',tex='rim',nrm='rim_n',metal=.6); mat('WheelLogo',tex='badge',cut=True); mat('BrakeDisc',tex='disc')
src=bpy.data.materials['57_F1_10_00']; log('caliper source',{k:[round(x,3) for x in v] for k,v in src.items() if 'olour' in k and hasattr(v,'__len__') and not isinstance(v,str)})
cc=list(src.get('PbrMaterialDiffuseColour',src.get('mMaterialDiffuse',[.02,.02,.02,1])))[:3]; mat('Caliper',tuple(cc),nrm='caliper_n')
BODY={'6F_1C_0B_00':'Paint','75_1C_0B_00':'BlackTrim','E7_A0_09_00':'Carbon','94_6E_0D_00':'Carbon','70_1C_0B_00':'Underside','14_04_0A_00':'Badges','EF_30_0E_00':'Interior','73_1C_0B_00':'MirrorGlass','72_1C_0B_00':'CabinGlass','F3_0D_10_00':'InnerGlass','7A_1C_0B_00':'Grille','4F_47_0B_00':'Engine','E0_04_0A_00':'Stripe','7A_6E_0D_00':'Projector','82_6E_0D_00':'LampHousing','83_6E_0D_00':'RedTailGlass','84_6E_0D_00':'Reflector','71_1C_0B_00':'LicencePlate','D1_1C_0B_00':'LicencePlate'}
WHEEL={'E7_08_11_00':'Tyre','8E_3F_0D_00':'Rim','8D_3F_0D_00':'Rim','15_04_0A_00':'WheelLogo','04_EE_01_00':'BrakeDisc','57_F1_10_00':'Caliper'}
mat('InnerGlass',(.05,.05,.05),alpha=.3)
src_body=bpy.data.objects['45_BD_DB_17']; keep=[]
def flat(o,name,table):
    mw=o.matrix_world.copy(); flip=mw.determinant()<0
    if flip:   # never Mesh.flip_normals() on a copy: Blender 3.6 copies share memory, it scrambles the UVs of the other copies
        me=bpy.data.meshes.new(name); bm=bmesh.new(); bm.from_mesh(o.data); bm.transform(mw); bmesh.ops.reverse_faces(bm,faces=bm.faces[:]); bm.to_mesh(me); bm.free()
        for m in o.data.materials: me.materials.append(m)
    else:
        me=o.data.copy(); me.name=name; me.calc_normals_split(); n=np.empty(len(me.loops)*3,'f4'); me.loops.foreach_get('normal',n); n=n.reshape(-1,3)
        me.transform(mw); R=np.array(mw.inverted().transposed().to_3x3()); n=n@R.T; n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9)
        me.use_auto_smooth=True; me.normals_split_custom_set(n.tolist())
    ob=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(ob)
    for i,m in enumerate(me.materials): me.materials[i]=M[table[m.name]]
    for u in [u.name for u in me.uv_layers if u.name!='UVMap']: me.uv_layers.remove(me.uv_layers[u])
    for c in list(me.color_attributes): me.color_attributes.remove(c)
    me['mw12']=1; keep.append(ob); return ob
body=flat(src_body,'Body',BODY); me=body.data
def slot(n):
    for i,m in enumerate(me.materials):
        if m==M[n]: return i
    me.materials.append(M[n]); return len(me.materials)-1
by=collections.defaultdict(list)
for p in me.polygons: by[me.materials[p.material_index].name].append(p)
uv=me.uv_layers['UVMap'].data
def sample(arr,p,n=6):   # max of a mask over a face (barycentric samples)
    A,B_,C=[uv[l].uv for l in p.loop_indices][:3]; h,w=arr.shape; v=0
    for i in range(n+1):
        for j in range(n+1-i):
            a=i/n; b=j/n; c=1-a-b; u=A.x*a+B_.x*b+C.x*c; t=A.y*a+B_.y*b+C.y*c; v=max(v,arr[int(t%1*h)%h,int(u%1*w)%w])
    return v
cnt=collections.Counter()
for p in by['LampHousing']:
    y=p.center.y
    if y>0 and abs(p.center.x)<.85 and sample(red,p)>.15: p.material_index=slot('TailLamps'); cnt['tail']+=1
    elif y<0 and sample(grn,p)>.15: p.material_index=slot('HeadLamps'); cnt['head']+=1
    else: cnt['housing']+=1
for p in by['Projector']:
    if p.center.y>0: p.material_index=slot('Reverse'); cnt['rear strip']+=1
bl=(px('F7_30_0E_00')[...,:3].max(2)<.15).astype('f4')
for p in by['Paint']:
    if sample(bl,p,4)>.5: p.material_index=slot('BlackTrim'); cnt['black paint faces']+=1
for p in by['Underside']:
    c=p.center
    if c.y>.6 and c.z>.45 and abs(c.x)<.75: p.material_index=slot('EngineBay'); cnt['engine bay']+=1
log('split',dict(cnt))
for o in list(bpy.data.objects):
    if o.type=='EMPTY' and o.get('placement'):
        for c in o.children:
            if c.type=='MESH' and c.get('renderable_index')==0 and c.parent==o: flat(c,{0:'Tyre',1:'Disc',2:'Rim',3:'Caliper'}[o['object_index']%4]+'_'+o['placement'],WHEEL)
for o in list(bpy.data.objects):
    if o not in keep: bpy.data.objects.remove(o,do_unlink=True)
for c in list(bpy.data.collections): bpy.data.collections.remove(c)
for _ in range(4): bpy.data.orphans_purge(do_local_ids=True,do_linked_ids=True,do_recursive=True)
for o in keep: log(o.name,len(o.data.polygons),[m.name for m in o.data.materials if m])
bpy.ops.wm.save_as_mainfile(filepath=out)
