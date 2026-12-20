"""blender -b <built car.blend> --python place_effects.py -- <bpr.blend> <vanilla donor.blend>
Moves the vanilla effect locators (headlights, tail/brake/reverse lights, sirens, exhaust/nitro) and the driver onto the
Burnout car. Effects live in body space (z up, -y front). Classes come from where each copy sits on the vanilla car;
targets come from the Burnout LightTags / GenericTags (converted with build_car's transform). Exhaust/nitro effects get
one copy per Burnout boost point (copies duplicated when there are too few). Other effects stay. Saves."""
import bpy, sys, re
from mathutils import Vector, Matrix
bpr, donor = sys.argv[sys.argv.index('--') + 1:][:2]
MODE0 = (sys.argv[sys.argv.index('--') + 1:] + ['both'] * 3)[2]
SNAP = {o: (o.name, o.matrix_world.copy()) for o in bpy.data.objects if o.type == 'EMPTY' and o.users_collection and o.users_collection[0].get('resource_type') in ('Effects', 'Effect')}
ROT = Matrix(((0, 1, 0), (-1, 0, 0), (0, 0, 1)))

# ---- Burnout tags -> HPR body space
with bpy.data.libraries.load(bpr) as (s, d): d.objects = [n for n in s.objects if n.startswith(('LightTag', 'GenericTag')) or 'WheelSpec' in n or n.startswith(('FL', 'FR', 'RL', 'RR'))] or list(s.objects)
tags = {}; spec_fr = None; tmp = [o for o in d.objects if o]
for o in tmp:
    t = o.get('TagPointType'); p = o.matrix_world.translation.copy()
    if t is not None: tags.setdefault(str(t), []).append(p)
    if o.get('WheelSide') == 'FR': spec_fr = p
wheel_fr = next(e for e in bpy.data.objects if e.type == 'EMPTY' and e.get('placement') == 'frontright').matrix_world.translation
dy = wheel_fr.y - (ROT @ spec_fr).y
H = lambda p: ROT @ p + Vector((0, dy, 0))
def T(*names): return [H(p) for n in names for p in tags.get(n, [])]
def side(pts, s): return [p for p in pts if (p.x > 0) == (s > 0)] or pts
head = T('E_TAGPOINT_LIGHTS_FRONTRUNNINGLEFT', 'E_TAGPOINT_LIGHTS_FRONTRUNNINGRIGHT') or T('E_TAGPOINT_LIGHTS_FRONTSPOTLEFT', 'E_TAGPOINT_LIGHTS_FRONTSPOTRIGHT')
brake = T('E_TAGPOINT_LIGHTS_BRAKELEFT', 'E_TAGPOINT_LIGHTS_BRAKERIGHT')
rev = T('E_TAGPOINT_LIGHTS_REVERSELEFT', 'E_TAGPOINT_LIGHTS_REVERSERIGHT')
boost = T('E_TAGPOINT_FXBOOSTPOINT1', 'E_TAGPOINT_FXBOOSTPOINT2')
known = {k for k in tags if k.startswith('E_TAGPOINT')}
siren_t = [H(p) for k, v in tags.items() if k not in known for p in v]          # numeric light tag types = police lights
for o in tmp: bpy.data.objects.remove(o)
print('FXT head %d brake %d reverse %d boost %d siren %d (dy %.3f)' % (len(head), len(brake), len(rev), len(boost), len(siren_t), dy))

# ---- vanilla body box + lightbar (donor) and new body box
with bpy.data.libraries.load(donor) as (s, d): d.objects = list(s.objects)
def box(objs):
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    return Vector(map(min, *[tuple(p) for p in pts])), Vector(map(max, *[tuple(p) for p in pts]))
vb = [o for o in d.objects if o and o.type == 'MESH' and o.users_collection == () and o.data.materials and any(m and 'PaintGloss' in str(m.get('shader_type', '')) for m in o.data.materials)]
vsir = [(o.matrix_world @ p.center) for o in d.objects if o and o.type == 'MESH' for p in o.data.polygons
        if o.data.materials and p.material_index < len(o.data.materials) and o.data.materials[p.material_index] and o.data.materials[p.material_index].get('shader_type') == 'Vehicle_Glass_LocalEmissive_Coloured']
vlo, vhi = box(vb); vbar = sum(vsir, Vector()) / len(vsir) if vsir else None
for o in d.objects:
    if o: bpy.data.objects.remove(o)
nb = [o for o in bpy.data.objects if o.type == 'MESH' and o.data.materials and any(m and 'PaintGloss' in str(m.get('shader_type', '')) for m in o.data.materials)]
nlo, nhi = box(nb)
nsir = [(o.matrix_world @ p.center) for o in bpy.data.objects if o.type == 'MESH' for p in o.data.polygons
        if p.material_index < len(o.data.materials) and o.data.materials[p.material_index] and o.data.materials[p.material_index].get('shader_type') == 'Vehicle_Glass_LocalEmissive_Coloured']
siren_n = siren_t or nsir

def cls(p):
    if vbar is not None and (Vector((p.x, p.y)) - Vector((vbar.x, vbar.y))).length < 0.6 and abs(p.z - vbar.z) < 0.25: return 'siren'
    front = p.y < vlo.y + 0.6; rear = p.y > vhi.y - 0.6
    if rear and 0.1 < p.z < 0.45: return 'exhaust'
    if front and 0.3 < p.z < 1.0: return 'head'
    if rear and 0.3 < p.z < 1.1: return 'tail'
    return None
fx = [o for o in bpy.data.objects if o.type == 'EMPTY' and o.parent is None and 'EffectId' in o.keys()]
groups = {}; whole = {}   # whole[e] = class when EVERY copy of the effect has it
for e in fx:
    ks = [cls(c.matrix_world.translation) for c in e.children]
    if ks and len(set(ks)) == 1 and ks[0]: whole[e] = ks[0]
    for c, k in zip(e.children, ks):
        if k == 'exhaust' and whole.get(e) != 'exhaust': continue     # mixed effects (dust, indicators) never count as exhaust
        if k: groups.setdefault(k, []).append(c)
def anchor(cs, s): pts = [c.matrix_world.translation for c in cs if (c.matrix_world.translation.x > 0) == (s > 0)]; return sum(pts, Vector()) / len(pts) if pts else None
moved = 0
for k, tgt in (('head', head), ('tail', brake), ('siren', siren_n)):
    cs = groups.get(k, [])
    if not cs or not tgt: continue
    A = {s: anchor(cs, s) for s in (1, -1)}; P = {c: c.matrix_world.translation.copy() for c in cs}   # before anything moves
    for c in cs:
        p = P[c]; s = 1 if p.x > 0 else -1
        a = A[s]; tp = side(tgt, s); t = sum(tp, Vector()) / len(tp)
        off = p - a if a is not None else Vector()
        if k == 'siren': off = Vector((off.x, off.y, 0))
        m = c.matrix_world.copy(); m.translation = t + off; c.matrix_world = m; moved += 1
# reverse-light effects: vanilla tail copies that are the lone copy of their effect and sit lowest/innermost are not separable,
# so every tail-class effect whose id appears exactly once goes to the reverse tag (vanilla HPR: single reverse layer)
# vanilla pattern (930, Impreza): the rear lamp has one effect id repeated in several Effect objects (tail/brake glow layers)
# plus effect ids used by a single Effect object = reverse light
tail_fx = [e for e, k in whole.items() if k == 'tail']
cnt = {}
for e in tail_fx: cnt[e['EffectId']] = cnt.get(e['EffectId'], 0) + 1
if rev and len(cnt) > 1 and max(cnt.values()) > 1:
    for e in tail_fx:
        if cnt[e['EffectId']] == 1 and len(e.children) <= 2:   # multi-copy single effects are LED strips (Tempesta), not reverse
            for c in e.children:
                s = 1 if c.matrix_world.translation.x > 0 else -1; tp = side(rev, s)
                m = c.matrix_world.copy(); m.translation = sum(tp, Vector()) / len(tp); c.matrix_world = m; print('FX reverse <-', e.name, e['EffectId'])
# exhaust / nitro: one copy per boost point
if boost:
    for e in [e for e, k in whole.items() if k == 'exhaust']:
        kids = sorted([c for c in e.children], key=lambda c: c.name)
        base, suf = e.name.split('.', 1)
        while len(kids) < len(boost):
            n = kids[0].copy(); [col.objects.link(n) for col in kids[0].users_collection]; n.parent = e; kids.append(n)
        for i, c in enumerate(kids):
            b = boost[i % len(boost)]; m = c.matrix_world.copy(); m.translation = b; c.matrix_world = m; moved += 1
        for c in kids: c.name = '__t'
        for i, c in enumerate(kids): c.name = '%s_copy_%d.%s' % (base, i, suf)
# driver: same relative spot inside the body box
drv = [o for o in bpy.data.objects if o.type == 'EMPTY' and o.users_collection and o.users_collection[0].get('resource_type') in ('Character', 'Driver')]
print('FX boxes vanilla %s..%s new %s..%s' % (tuple(round(x, 2) for x in vlo), tuple(round(x, 2) for x in vhi), tuple(round(x, 2) for x in nlo), tuple(round(x, 2) for x in nhi)))
bpy.context.view_layer.update()
GR = Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0)))   # driver matrix_world translation is in the game's Y-up frame: body = GR @ t (verified by export round trip)
for o in drv:
    t = o.matrix_world.translation.copy(); p = GR @ t; r = Vector(((p[i] - vlo[i]) / ((vhi[i] - vlo[i]) or 1) for i in range(3)))
    q = Vector((nlo[i] + r[i] * (nhi[i] - nlo[i]) for i in range(3)))
    m = o.matrix_world.copy(); m.translation = GR.inverted() @ q; o.matrix_world = m; bpy.context.view_layer.update()
    print('FX driver body %s -> %s' % (tuple(round(x, 2) for x in p), tuple(round(x, 2) for x in q)))
# single-colour bars: 'red' (SI-7 beacon) drops the blue-side siren effects (left, +x) and renumbers; 'blue' keeps all (vanilla blue-only cars)
MODE = sys.argv[sys.argv.index('--') + 3] if len(sys.argv) > sys.argv.index('--') + 3 else 'both'
if MODE == 'red':
    drop = [e for e in fx if whole.get(e) == 'siren' and all(c.matrix_world.translation.x > 0 for c in e.children)]
    for e in drop:
        for c in list(e.children): bpy.data.objects.remove(c, do_unlink=True)
        bpy.data.objects.remove(e, do_unlink=True)
    rest = sorted([o for o in bpy.data.objects if o.type == 'EMPTY' and o.parent is None and 'EffectId' in o.keys()], key=lambda o: int(o.name.split('_')[1].split('.')[0]))
    for o in rest:
        o.name = '__e' + o.name
        for c in o.children: c.name = '__c' + c.name
    for i, o in enumerate(rest):
        suf = o.name.split('.', 1)[1]; o.name = 'Effect_%d.%s' % (i, suf)
        for j, c in enumerate(sorted(o.children, key=lambda c: c.name)): c.name = 'Effect_%d_copy_%d.%s' % (i, j, suf)
    print('FX red-only: dropped %d blue-side siren effects, %d effects renumbered' % (len(drop), len(rest)))
if MODE0 == 'driver':   # user places effects himself: put every effect locator back exactly as vanilla, drop added copies
    for o in [o for o in bpy.data.objects if o.type == 'EMPTY' and o.users_collection and o.users_collection[0].get('resource_type') in ('Effects', 'Effect') and o not in SNAP]:
        bpy.data.objects.remove(o, do_unlink=True)          # copies added for exhaust points
    for o in SNAP: o.name = '__r' + o.name
    for o in sorted(SNAP, key=lambda o: o.parent is not None):   # parents first, then children (world matrices)
        o.name = SNAP[o][0]; o.matrix_world = SNAP[o][1]
    print('FX driver-only: %d effect locators restored to vanilla' % len(SNAP))
else:
    print('FX classes', {k: len(v) for k, v in groups.items()}, 'moved', moved)
bpy.ops.wm.save_mainfile()
