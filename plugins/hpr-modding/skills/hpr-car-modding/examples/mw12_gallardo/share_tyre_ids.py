"""Stock tyres after fit_stock_tyres.py: new hex IDs, the left tyre shares the right one's mesh when they are equal (no extra Models)."""
import bpy, sys, os, numpy as np; sys.path.insert(0, os.environ['HPR_SCRIPTS']); import hpr_common as H
w=H.sub('_Wheels'); E={e['object_index']:e for e in w.objects if e.type=='EMPTY'}; n=0
co=lambda o:np.array([tuple(o.matrix_basis@v.co) for v in o.data.vertices])
for i in (0,8):
    for r in list(E[i].children):
        l=next(c for c in E[i+4].children if c.get('renderable_index')==r.get('renderable_index')); d=abs(co(r)-co(l)).max()
        if d>5e-4: raise SystemExit('ERR left/right tyre differ by %.5f'%d)
        l.matrix_basis=r.matrix_basis.copy(); l.data=r.data; h=H.new_hex_id(); r.name=h; l.name=h+'.001'; r.data.name=h; n+=1
print('TYREID',n,'pairs share one mesh'); bpy.ops.wm.save_mainfile()
