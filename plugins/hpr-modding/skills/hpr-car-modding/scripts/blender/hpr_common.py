"""Shared helpers for the HPR Blender tools (imported by them; not run on its own)."""
import bpy, bmesh, os, re, random, math
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.normpath(os.path.join(HERE, '..', '..'))
MATLIB = os.path.join(SKILL, 'references', 'materials', 'hpr_materials.blend')
ADDONS = os.environ.get('HPR_ADDONS_DIR') or os.path.expandvars(r'%APPDATA%\Blender Foundation\Blender\3.6\scripts\addons')
LIBTEX = os.path.join(ADDONS, 'NeedForSpeedHotPursuit', 'NFSHPR_Library_PC', 'Texture')
HEX = re.compile(r'^[0-9A-F]{2}(_[0-9A-F]{2}){3}$')
PLATE_TEX = '10_C3_82_CD'
PLATE_RX = re.compile(r'licen[cs]e|plate|kenteken|nummerplaat|numberplate|reg_?plate', re.I)
NOT_PLATE_RX = re.compile(r'manufacturer|skid|base_?plate|plated|chrome', re.I)


def args():
    a = sys_argv()
    flags, pos, i = {}, [], 0
    while i < len(a):
        if a[i].startswith('--'):
            if i + 1 < len(a) and not a[i + 1].startswith('--'):
                flags[a[i]] = a[i + 1]; i += 2
            else:
                flags[a[i]] = True; i += 1
        else:
            pos.append(a[i]); i += 1
    return pos, flags


def sys_argv():
    import sys
    return sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []


def lib_path(name):
    return os.path.join(LIBTEX, name + '.dds')


def lib_image(name):
    """One datablock per game-library texture, pointed at the user's game library."""
    im = bpy.data.images.get(name)
    if im is None:
        im = bpy.data.images.load(lib_path(name), check_existing=True) if os.path.exists(lib_path(name)) else bpy.data.images.new(name, 4, 4)
        im.name = name
    im['is_shared_asset'] = True
    if im.packed_file: im.unpack(method='REMOVE')
    im.source = 'FILE'; im.filepath = lib_path(name)
    return im


def new_hex_id():
    used = {x.name.split('.')[0] for coll in (bpy.data.images, bpy.data.materials, bpy.data.objects, bpy.data.meshes) for x in coll}
    while True:
        h = '_'.join('%02X' % random.randint(0, 255) for _ in range(4))
        if h not in used: return h


def texture_dir(flags=None):
    d = (flags or {}).get('--textures') or os.path.join(os.path.dirname(bpy.data.filepath) or os.getcwd(), 'textures', 'build')
    os.makedirs(d, exist_ok=True)
    return d


def save_png(im, folder):
    path = os.path.join(folder, im.name + '.png')
    im.pixels[0]     # load the pixels NOW: Blender loads lazily, after the path changes it would read (and save back) an older file of that name
    im.filepath_raw = path; im.file_format = 'PNG'; im.save()
    im.source = 'FILE'; im.filepath = path
    return path


def solid_image(rgba, folder, size=4, gradient=None):
    """Solid (or vertical-gradient) PNG with a fresh hex ID: lamp lightmaps, flat colours."""
    name = new_hex_id()
    im = bpy.data.images.new(name, size, size, alpha=True)
    px = []
    for y in range(size):
        c = list(rgba)
        if gradient:   # gradient = (channel index, low, high) along v
            ch, lo, hi = gradient; c[ch] = lo + (hi - lo) * y / max(1, size - 1)
        px += [*c[:3], c[3] if len(c) > 3 else 1.0] * size
    im.pixels = px
    im['is_shared_asset'] = False
    save_png(im, folder)
    return im


def veh_collection():
    return next((c for c in bpy.data.collections if c.name.startswith('VEH_') and c.name.endswith('_MS')), None)


def sub(suffix):
    return next((c for c in bpy.data.collections if c.name.endswith(suffix)), None)


def collection_meshes(coll):
    out = []
    def walk(c):
        out.extend(o for o in c.objects if o.type == 'MESH')
        for ch in c.children: walk(ch)
    if coll: walk(coll)
    return out


def graphics_parts():
    g = sub('_Graphics')
    return sorted([o for o in g.objects if o.type == 'EMPTY' and 'object_index' in o], key=lambda o: o['object_index']) if g else []


def body_mesh():
    parts = graphics_parts()
    if not parts: return None
    ms = [c for c in parts[0].children if c.type == 'MESH']
    return max(ms, key=lambda o: len(o.data.polygons)) if ms else None


def armature():
    """The vehicle Skeleton armature (not the ControlMesh one, which also is an armature)."""
    sk = sub('_Skeleton')
    a = next((o for o in (sk.objects if sk else []) if o.type == 'ARMATURE'), None)
    if a: return a
    arms = [o for o in bpy.data.objects if o.type == 'ARMATURE' and not any(c.name.endswith('_ControlMesh') for c in o.users_collection)]
    return min(arms, key=lambda o: len(o.data.bones)) if arms else None


def base_image(mat):
    """The car's own colour texture for a material: HPR diffuse sampler, else Principled Base Color upstream."""
    if not mat or not mat.node_tree: return None
    n = mat.node_tree.nodes.get('DiffuseTextureSampler')
    if n is not None and n.type == 'TEX_IMAGE' and n.image is not None and not n.image.get('is_shared_asset'):
        return n.image
    b = next((x for x in mat.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'), None)
    if b is None: return None
    SKIP_INPUTS = {'Fac', 'Factor', 'Normal', 'Height', 'Strength', 'Distance', 'Vector', 'Alpha'}
    def ok(im):
        return (im is not None and not im.get('is_shared_asset') and im.name.split('.')[0] not in BLACK_LIB
                and not is_normal_map(im, mat))      # never a library texture, a black lightmap or a NORMAL MAP as colour
    def up(s, d=0):
        if d > 6 or not s.is_linked: return None
        nd = s.links[0].from_node
        if nd.type == 'TEX_IMAGE':
            return nd.image if ok(nd.image) else None
        if nd.type in ('NORMAL_MAP', 'BUMP', 'VERTEX_COLOR', 'ATTRIBUTE'): return None
        ins = [i for i in nd.inputs if i.name not in SKIP_INPUTS]   # mixes: the colour inputs only, never the mask (Fac)
        for i in ins:
            r = up(i, d + 1)
            if r: return r
        return None
    return up(b.inputs['Base Color'])


def source_normal_image(mat):
    """The source material's own tangent normal map (wired into the Principled Normal), if any."""
    if not mat or not mat.node_tree: return None
    b = next((x for x in mat.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'), None)
    if b is None or not b.inputs['Normal'].is_linked: return None
    n = b.inputs['Normal'].links[0].from_node
    if n.type == 'NORMAL_MAP' and n.inputs['Color'].is_linked and n.inputs['Color'].links[0].from_node.type == 'TEX_IMAGE':
        return n.inputs['Color'].links[0].from_node.image
    return None


def colour_mapping(mat):
    """(uv layer name, Mapping node) feeding the material's colour image: tiling/offset that must be baked into the UVs."""
    if not mat or not mat.node_tree: return None, None
    im = base_image(mat)
    for n in mat.node_tree.nodes:
        if n.type == 'TEX_IMAGE' and n.image == im and n.inputs['Vector'].is_linked:
            m = n.inputs['Vector'].links[0].from_node; uvname = None
            if m.type == 'MAPPING':
                src = m.inputs['Vector'].links[0].from_node if m.inputs['Vector'].is_linked else None
                if src is not None and src.type == 'UVMAP': uvname = src.uv_map or None
                return uvname, m
            if m.type == 'UVMAP': return m.uv_map or None, None
    return None, None


def bake_mapping_into_uvs(mat):
    """Apply the material's Mapping node (scale/rotation/offset) and UV-layer choice to UVMap of every face using it,
    so the exporter (which ignores Mapping nodes) shows the same tiling. Returns faces changed."""
    import math
    if mat is None or mat.get('shader_type') or mat.get('hpr_preset'): return 0   # source materials only: never re-bake an HPR material
    uvname, mp = colour_mapping(mat)
    if mp is None and not uvname: return 0
    S = mp.inputs['Scale'].default_value if mp else (1, 1, 1); L = mp.inputs['Location'].default_value if mp else (0, 0, 0)
    rz = mp.inputs['Rotation'].default_value[2] if mp else 0.0
    if mp is not None and mp.vector_type not in ('POINT', 'TEXTURE'): return 0
    c, s = math.cos(rz), math.sin(rz); n = 0
    for o in bpy.data.objects:
        if o.type != 'MESH' or mat.name not in [x.material.name for x in o.material_slots if x.material]: continue
        dst = o.data.uv_layers.get('UVMap'); src = o.data.uv_layers.get(uvname) if uvname else dst
        if dst is None or src is None: continue
        mi = [x.material.name if x.material else None for x in o.material_slots].index(mat.name)
        for p in o.data.polygons:
            if p.material_index != mi: continue
            for li in p.loop_indices:
                u, v = src.data[li].uv
                if mp is not None:
                    if mp.vector_type == 'POINT':
                        u, v = u * S[0], v * S[1]; u, v = u * c - v * s, u * s + v * c; u, v = u + L[0], v + L[1]
                    else:   # TEXTURE = inverse
                        u, v = u - L[0], v - L[1]; u, v = u * c + v * s, -u * s + v * c; u, v = u / (S[0] or 1), v / (S[1] or 1)
                dst.data[li].uv = (u, v)
            n += 1
    return n


def hpr_normal_image(folder, src=None, colour=None, strength=2.0):
    """HPR-format normal map (X in ALPHA, Y in GREEN, R = B = 0, like the game's flat normal E7_A5_A4_93):
    converted from a tangent RGB normal map (src), or generated from a colour texture's brightness (colour)."""
    import numpy as np
    im = src or colour; w, h = im.size
    a = np.empty(w * h * 4, dtype=np.float32); im.pixels.foreach_get(a); a = a.reshape(h, w, 4)
    if src is not None:
        nx, ny = a[..., 0] * 2 - 1, a[..., 1] * 2 - 1
        if a[..., :3].max() < 0.02: nx = ny = np.zeros((h, w), np.float32)   # all-black source = invalid -> flat normal
    else:
        g = a[..., :3].mean(-1)
        nx = -(np.roll(g, -1, 1) - np.roll(g, 1, 1)) * strength; ny = -(np.roll(g, -1, 0) - np.roll(g, 1, 0)) * strength
        l = np.sqrt(nx * nx + ny * ny + 1); nx, ny = nx / l, ny / l
    out = np.zeros_like(a); out[..., 1] = np.clip(ny * 0.5 + 0.5, 0, 1); out[..., 3] = np.clip(nx * 0.5 + 0.5, 0, 1)
    new = bpy.data.images.new(new_hex_id(), w, h, alpha=True); new.colorspace_settings.name = 'Non-Color'   # BEFORE the pixels: changing it later blanks the image
    new.pixels.foreach_set(out.ravel()); new['is_shared_asset'] = False
    save_png(new, folder)
    return new



def base_colour(mat):
    b = next((x for x in mat.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'), None) if mat and mat.node_tree else None
    return tuple(b.inputs['Base Color'].default_value) if b else tuple(mat.diffuse_color) if mat else (0.5, 0.5, 0.5, 1)


def steering_bone(flags):
    """Steering bone: --steer-bone; else the bone whose head sits where a steering wheel sits (off-centre, 0.55-1.1 m up,
    in the front half of the cabin). Returns (armature, bone name or None)."""
    arm = armature()
    if arm is None: return None, None
    if isinstance(flags.get('--steer-bone'), str): return arm, flags['--steer-bone']
    best = None
    for b in arm.data.bones:
        h = arm.matrix_world @ b.head_local
        if 0.2 < abs(h.x) < 0.6 and 0.55 < h.z < 1.1 and -1.2 < h.y < 0.6:
            n = sum(1 for o in collection_meshes(sub('_Graphics')) if o.vertex_groups.get(b.name))
            score = (n, -abs(abs(h.x) - 0.38))
            if best is None or score > best[0]: best = (score, b.name)
    return arm, best[1] if best else None


def group_centre(gname):
    """World bbox centre of all part-1 verts weighted to a vertex group."""
    pts = []
    for part in graphics_parts():
        for o in [c for c in part.children if c.type == 'MESH']:
            gi = o.vertex_groups.get(gname)
            if gi is None: continue
            for v in o.data.vertices:
                if any(g.group == gi.index and g.weight > 0.5 for g in v.groups): pts.append(o.matrix_world @ v.co)
    if not pts: return None
    return Vector([(min(p[i] for p in pts) + max(p[i] for p in pts)) / 2 for i in range(3)])


def move_bone_head(arm, bname, world_target):
    bpy.context.view_layer.objects.active = arm; arm.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    eb = arm.data.edit_bones[bname]; old = eb.head.copy()
    d = arm.matrix_world.inverted() @ world_target - eb.head; eb.head += d; eb.tail += d
    bpy.ops.object.mode_set(mode='OBJECT')
    return old, arm.data.bones[bname].head_local.copy()


def islands(bm, faces):
    seen, out = set(), []
    fs = set(faces)
    for f0 in faces:
        if f0.index in seen: continue
        st = [f0]; seen.add(f0.index); isl = []
        while st:
            f = st.pop(); isl.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g in fs and g.index not in seen: seen.add(g.index); st.append(g)
        out.append(isl)
    return out


def has_pattern(m):
    """True if the material's colour texture shows anything (not missing, not one flat colour): only then do its UVs matter in game."""
    import numpy as np
    n = m.node_tree.nodes.get('DiffuseTextureSampler') if m and m.node_tree else None; im = n.image if n else None
    if im is None or not im.size[0]: return False
    a = np.empty(im.size[0] * im.size[1] * 4, dtype=np.float32); im.pixels.foreach_get(a); return float(a.reshape(-1, 4).std(0).max()) > 1e-3


def uv_clashes(me, tol=2e-3):
    """{material: vertices whose faces (same material) disagree on UVMap}, patterned textures only (paint, glass and flat colours don't care). The exporter keeps one UV per vertex, so each of these is garbled in game."""
    import numpy as np
    if 'UVMap' not in me.uv_layers or not len(me.loops): return {}
    n = len(me.loops); V = np.empty(n, np.int64); me.loops.foreach_get('vertex_index', V)
    mi = np.empty(len(me.polygons), np.int64); lt = mi.copy(); me.polygons.foreach_get('material_index', mi); me.polygons.foreach_get('loop_total', lt); L = np.repeat(mi, lt)
    U = np.empty(n * 2, np.float32); me.uv_layers['UVMap'].data.foreach_get('uv', U); U = U.reshape(-1, 2); out = {}
    for i in np.unique(L):
        s = L == i; lo = np.full((len(me.vertices), 2), np.inf); hi = -lo; np.minimum.at(lo, V[s], U[s]); np.maximum.at(hi, V[s], U[s])
        used = np.unique(V[s]); c = int(((hi[used] - lo[used]).max(1) > tol).sum())
        m = me.materials[i] if i < len(me.materials) else None
        if c and has_pattern(m): out[m.name] = c
    return out


def relevel_image(im, folder, kind):
    """A new PNG from the car's own texture. 'gloss': dark plastic -> near black (linear 0.004 like the stock gloss blacks; lighter parts of an
    atlas are kept). 'carbon': same weave, mean 0.08 / std 0.023 like the Chiron's weave (0.16 was far too bright in game)."""
    import numpy as np
    w, h = im.size; a = np.empty(w * h * 4, dtype=np.float32); im.pixels.foreach_get(a); a = a.reshape(h, w, 4).copy(); c = a[..., :3]; lum = c.mean(-1, keepdims=True)
    if kind == 'gloss':
        k = np.clip((lum - 0.2) / 0.1, 0, 1); a[..., :3] = 0.0588 * (1 - k) + c * k
    else:
        a[..., :3] = np.clip(0.08 + (c - c.mean()) * min(4.0, 0.023 / max(1e-4, float(lum.std()))), 0.02, 0.2)
    a[..., 3] = 1
    o = bpy.data.images.new(new_hex_id(), w, h, alpha=True); o.pixels.foreach_set(a.ravel()); o['is_shared_asset'] = False
    save_png(o, folder); return o


PANEL_AREA = 0.05   # m2: a connected piece bigger than this on a badge material is a body panel, not a badge


def badge_panels(o, mat, min_area=PANEL_AREA):
    """[(face indices, area m2)] of connected pieces (joined by vertex position) of mat on o that are too big to be a badge."""
    me = o.data; sl = [i for i, m in enumerate(me.materials) if m == mat]
    fs = [p for p in me.polygons if p.material_index in sl]
    if not fs or sum(p.area for p in fs) < min_area: return []
    par = {}
    def find(x):
        while par[x] != x: par[x] = par[par[x]]; x = par[x]
        return x
    key = lambda v: tuple(round(c, 4) for c in me.vertices[v].co)
    for p in fs:
        ks = [key(v) for v in p.vertices]
        for k in ks: par.setdefault(k, k)
        for k in ks[1:]: par[find(k)] = find(ks[0])
    g = {}
    for p in fs: g.setdefault(find(key(p.vertices[0])), []).append(p)
    return [([p.index for p in r], sum(p.area for p in r)) for r in g.values() if sum(p.area for p in r) > min_area]


# ---------------------------------------------------------------- texture safety rules
# A car gets ONLY its own textures + reference VALUES/node names + these game-generic library maps.
GENERIC_LIB = {'13_94_2A_CA': 'AO', '11_BF_74_F7': 'crumple', '85_68_7E_F0': 'scratch', '89_20_8C_6D': 'black lightmap',
               'E7_A5_A4_93': 'flat normal (HPR format)', '1A_25_C4_3C': 'disc SpecularAndAO', 'EB_1B_16_5D': 'default lightmap (black: lightmap slots ONLY)'}
BLACK_LIB = {'EB_1B_16_5D', '89_20_8C_6D'}   # solid black: fine as an OFF lightmap, renders the part BLACK in an AO slot
WHITE_AO = '13_94_2A_CA'                     # the game's neutral (white) AO
AO_SLOTS = ('AoMapTextureSampler',)


def is_black_texture(im):
    if im is None: return False
    if im.name.split('.')[0] in BLACK_LIB: return True
    st = image_stats(im)
    return bool(st) and max(st[:3]) < 0.2
ROLE_LIB = {'plate': {'10_C3_82_CD', '19_97_AA_7C'}}       # part-specific library textures, only for that role
NORMAL_RX = re.compile(r'normal|nrm|_nor\b|_n\b|_n_|bump|height', re.I)
COLOUR_SLOTS = ('DiffuseTextureSampler', 'DiffuseSampler', 'BlurDiffuseTextureSampler')
NORMAL_SLOTS = ('NormalTextureSampler', 'BlurNormalTextureSampler', 'ExternalNormalTextureSampler', 'InternalNormalTextureSampler')


def image_stats(im, samples=4096):
    """Mean RGBA of an image from a sparse sample (0..1)."""
    try:
        w, h = im.size
        if not w or not h: return None
        import numpy as np
        a = np.empty(w * h * 4, dtype=np.float32); im.pixels.foreach_get(a); a = a.reshape(-1, 4)
        step = max(1, len(a) // samples)
        return tuple(float(x) for x in a[::step].mean(0))
    except Exception:
        return None


def is_normal_map(im, mat=None):
    """True if an image is a normal/bump map: by name, by colour space, by wiring, or by its lavender colour."""
    if im is None: return False
    if NORMAL_RX.search(im.name) or NORMAL_RX.search(os.path.basename(im.filepath or '')): return True
    if im.colorspace_settings.name in ('Non-Color', 'Raw', 'Linear'):
        if mat and mat.node_tree and any(n.type == 'TEX_IMAGE' and n.image == im and any(l.to_node.type in ('NORMAL_MAP', 'BUMP') for o in n.outputs for l in o.links) for n in mat.node_tree.nodes):
            return True
    if mat and mat.node_tree:
        for n in mat.node_tree.nodes:
            if n.type == 'TEX_IMAGE' and n.image == im:
                for o in n.outputs:
                    for l in o.links:
                        if l.to_node.type in ('NORMAL_MAP', 'BUMP'): return True
    st = image_stats(im)
    if st:   # tangent-space normal map: R and G around 0.5, B high (lavender)
        r, g, b = st[:3]
        if abs(r - 0.5) < 0.12 and abs(g - 0.5) < 0.12 and b > 0.75: return True
    return False


def is_hpr_normal(im):
    """HPR normal maps keep X in alpha and Y in green (R == B, alpha varies). An RGB tangent map (blue ~1, alpha 1) is NOT HPR format."""
    if im is None: return True
    if im.get('is_shared_asset'): return im.name.split('.')[0] in ('E7_A5_A4_93',) or not im.name.startswith('66_B5')
    st = image_stats(im)
    if not st: return False
    r, g, b, a = st
    return not (b > 0.75 and a > 0.97)


class _Ref:
    def __init__(self, objects, materials, images): self.objects, self.materials, self.images = objects, materials, images


_REF_CACHE = {}
def load_reference(path):
    """Objects/materials/images of the stock reference blend. Safe when the reference IS the open file, and loaded once per run."""
    if not path: return None
    if os.path.normcase(os.path.abspath(path)) == os.path.normcase(os.path.abspath(bpy.data.filepath or '')):
        return _Ref(list(bpy.data.objects), list(bpy.data.materials), list(bpy.data.images))
    if path not in _REF_CACHE:
        with bpy.data.libraries.load(path, link=False) as (df, dt):
            dt.objects = list(df.objects); dt.materials = list(df.materials); dt.images = list(df.images)
        _REF_CACHE[path] = _Ref([o for o in dt.objects if o], [m for m in dt.materials if m], [i for i in dt.images if i])
    return _REF_CACHE[path]


# ---- the skill's own bookkeeping (which preset, lamp channel, ...) NEVER goes into the .blend: it lives in <car>\work\hpr_tags.json
TAG_KEYS = ('hpr_preset', 'hpr_preset_source', 'hpr_lamp_channel', 'hpr_lamp_tint', 'hpr_cutout', 'hpr_badge_solid', 'hpr_uvs_from_source')
RAW_TAGGED = []   # materials that had hpr_* custom properties IN the .blend when it was opened (the audit fails on them)

def tags_path(blend=None):
    blend = blend or bpy.data.filepath
    return os.path.join(os.path.dirname(blend), 'work', 'hpr_tags.json') if blend else None

def load_tags():
    """Put the side-file tags back on the materials, in memory only (scripts read them like before)."""
    import json
    RAW_TAGGED[:] = [m.name for m in bpy.data.materials if any(k in m.keys() for k in TAG_KEYS)]
    p = tags_path()
    if not p or not os.path.exists(p): return
    data = json.load(open(p, encoding='utf-8')).get('materials', {})
    for m in bpy.data.materials:
        for k, v in data.get(m.name, {}).items():
            if k not in m.keys(): m[k] = v

def strip_tags():
    """Move every hpr_* tag off the materials into work\hpr_tags.json. Returns what was moved (to put back in memory)."""
    import json
    p = tags_path(); moved = {}
    for m in bpy.data.materials:
        t = {k: (m[k] if isinstance(m[k], (str, int, float)) else list(m[k])) for k in TAG_KEYS if k in m.keys()}
        if t: moved[m.name] = t
        for k in t: del m[k]
    if p and moved:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        old = json.load(open(p, encoding='utf-8')).get('materials', {}) if os.path.exists(p) else {}
        old.update(moved); json.dump({'about': 'hpr-car-modding bookkeeping (preset per material). Not part of the mod.', 'materials': old}, open(p, 'w', encoding='utf-8'), indent=1)
    return moved

def save_clean(filepath=None, copy=False):
    """Save the .blend without the skill's tags (they go to work\hpr_tags.json), then put them back in memory."""
    moved = strip_tags()
    try:
        if filepath: bpy.ops.wm.save_as_mainfile(filepath=filepath, copy=copy)
        else: bpy.ops.wm.save_mainfile()
    finally:
        for n, t in moved.items():
            m = bpy.data.materials.get(n)
            if m is not None:
                for k, v in t.items(): m[k] = v

def save(flags):
    """Save the build without anything loaded from the reference that isn't used (orphans), so it never bloats the file,
    and without the skill's own tags (work\hpr_tags.json holds them)."""
    if '--save' not in flags: return
    for _ in range(3): bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    save_clean(); print('SAVED', bpy.data.filepath)


# ---------------------------------------------------------------- red tail / brake lamps
BRAKE_RED = (1.0, 0.035, 0.015)   # linear colour of a lit brake lamp (the Chiron's red tail copy)


def is_red_texture(im):
    st = image_stats(im)
    if not st: return False
    r, g, b = st[:3]
    return r > 0.08 and r > 2.0 * g and r > 2.0 * b


def hex_to_linear(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def tint_image(im, folder, colour):
    """Tinted copy of a lamp texture in any colour (linear RGB): brightness and detail kept. New hex-ID PNG."""
    return red_tint_image(im, folder, colour)


def vertex_colour_mean(mat):
    """Average source vertex colour (not VColor1) over the faces using a material: CSR2 rips colour untextured parts this way."""
    import numpy as np
    acc, n = np.zeros(3), 0
    for o in bpy.data.objects:
        if o.type != 'MESH' or mat.name not in [s.name for s in o.material_slots if s.material]: continue
        ca = next((a for a in o.data.color_attributes if a.name != 'VColor1'), None)
        if ca is None: continue
        mi = [s.material.name if s.material else None for s in o.material_slots].index(mat.name)
        for p in o.data.polygons:
            if p.material_index != mi: continue
            idx = p.loop_indices if ca.domain == 'CORNER' else p.vertices
            for i in list(idx)[:3]: acc += np.array(ca.data[i].color[:3]); n += 1
    return tuple(acc / n) if n else None


def red_tint_image(im, folder, colour=None):
    """Red copy of a (white/neutral) lamp texture: brightness and detail kept, colour = brake red. New hex-ID PNG."""
    colour = colour or BRAKE_RED
    import numpy as np
    w, h = im.size
    a = np.empty(w * h * 4, dtype=np.float32); im.pixels.foreach_get(a); a = a.reshape(-1, 4)
    lum = np.clip(a[:, :3].max(1), 0.0, 1.0)
    lum = np.maximum(lum ** 0.8, 0.12)                       # keep the lamp pattern, never fully black
    out = np.empty_like(a); out[:, 0] = lum * colour[0]; out[:, 1] = lum * colour[1]; out[:, 2] = lum * colour[2]; out[:, 3] = a[:, 3]
    red = bpy.data.images.new(new_hex_id(), w, h, alpha=True); red.pixels.foreach_set(out.ravel()); red['is_shared_asset'] = False
    save_png(red, folder)
    return red


def cutout_image(im, folder, threshold=0.08):
    """Copy of a badge/decal texture with real transparency: its own alpha if it has some, else alpha from brightness
    against the background (the border colour). Returns (image, transparent share)."""
    import numpy as np
    w, h = im.size
    a = np.empty(w * h * 4, dtype=np.float32); im.pixels.foreach_get(a); a = a.reshape(h, w, 4)
    if (a[..., 3] < 0.5).mean() > 0.05: return im, float((a[..., 3] < 0.5).mean())
    lum = a[..., :3].max(-1); bg = np.median(np.concatenate([lum[0], lum[-1], lum[:, 0], lum[:, -1]]))
    alpha = np.clip((np.abs(lum - bg) - threshold) / max(1e-3, 0.25 - threshold), 0, 1)
    out = a.copy(); out[..., 3] = alpha
    new = bpy.data.images.new(new_hex_id(), w, h, alpha=True); new.pixels.foreach_set(out.astype(np.float32).ravel()); new['is_shared_asset'] = False
    save_png(new, folder)
    return new, float((alpha < 0.5).mean())


def effective_colour(mat):
    """The colour a material actually shows now (linear RGB): its colour texture's mean (ANY texture, library ones included,
    e.g. a black library texture used as matte black), else its HPR materialDiffuse, else the source colour x vertex colour."""
    if mat is None or not mat.node_tree: return (0.5, 0.5, 0.5)
    d = mat.node_tree.nodes.get('DiffuseTextureSampler')
    im = d.image if d is not None and d.type == 'TEX_IMAGE' else None
    if im is None:
        b = next((x for x in mat.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'), None)
        if b is not None and b.inputs['Base Color'].is_linked:
            def up(s, k=0):
                if k > 6 or not s.is_linked: return None
                n = s.links[0].from_node
                if n.type == 'TEX_IMAGE': return n.image
                for i in n.inputs:
                    if i.name in ('Fac', 'Factor', 'Normal'): continue
                    r = up(i, k + 1)
                    if r: return r
            im = up(b.inputs['Base Color'])
    st = image_stats(im) if im is not None else None
    if st: return tuple(st[:3])
    if mat.get('materialDiffuse') is not None: return tuple(list(mat['materialDiffuse'])[:3])
    vc = vertex_colour_mean(mat); bc = base_colour(mat)[:3]
    return tuple(a * b for a, b in zip(bc, vc)) if vc else tuple(bc)


def luminance(c): return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


BLACK_FLOOR = 0.018   # linear luminance (~sRGB 35): darkest colour a part may have. Pure 0 renders as a flat "NULL BLACK" hole in game
def no_null_black(c):
    """Lift a near-zero colour to the black floor (hue kept): gloss-black trim still has to shade and reflect."""
    l = luminance(c[:3])
    if l >= BLACK_FLOOR: return tuple(c[:3])
    if l < 1e-4: return (BLACK_FLOOR, BLACK_FLOOR, BLACK_FLOOR * 1.08)
    k = BLACK_FLOOR / l; return tuple(min(1.0, x * k) for x in c[:3])

def wheel_winding_mismatches():
    """Right-side wheel meshes whose winding is opposite to their mirrored left twin: [(right, left)]."""
    from mathutils import Vector
    def side(o):
        p = o.parent
        while p is not None:
            pl = str(p.get('placement', '')).lower()
            if pl.endswith('left') or pl.endswith('right'): return 'left' if pl.endswith('left') else 'right'
            p = p.parent
        return None
    def volume(o):
        vs = [v.co for v in o.data.vertices]; s = 0.0   # LOCAL winding: the game mirrors right wheels itself
        for p in o.data.polygons:
            a = vs[p.vertices[0]]
            for i in range(1, len(p.vertices) - 1): s += a.dot(vs[p.vertices[i]].cross(vs[p.vertices[i + 1]]))
        return s / 6
    def centre(o): return o.matrix_world @ (sum((Vector(c) for c in o.bound_box), Vector()) / 8)
    def closed(o):
        import bmesh
        bm = bmesh.new(); bm.from_mesh(o.data); bad = sum(1 for e in bm.edges if not e.is_manifold); n = len(bm.edges); bm.free()
        return n > 0 and bad <= 0.25 * n   # tyres are open at the bead (~17 %); rims with many open shells are skipped
    wheels = [o for o in bpy.data.objects if o.type == 'MESH' and side(o)]
    lefts = [o for o in wheels if side(o) == 'left']; out = []
    for r in [o for o in wheels if side(o) == 'right']:
        mats = sorted(s.material.name for s in r.material_slots if s.material)
        cand = [l for l in lefts if sorted(s.material.name for s in l.material_slots if s.material) == mats]
        if not cand: continue
        c = centre(r); twin = min(cand, key=lambda l: (centre(l) - Vector((-c.x, c.y, c.z))).length)
        if not closed(r) or not closed(twin): continue   # volume sign only means 'normals outward' on a closed mesh
        vr, vl = volume(r), volume(twin)
        if abs(vr) > 1e-9 and abs(vl) > 1e-9 and (vr > 0) != (vl > 0): out.append((r, twin))
    return out


def shared_id_conflicts():
    """Objects the exporter would merge: it cuts names at the first '.', so 'AB_CD_EF_01.001' IS Model/Renderable
    AB_CD_EF_01 and only the first is written; the game then shows THAT mesh (its local geometry + UVs) under the twin's
    transform. So a twin previews honestly only when its local mesh is the same. Ford GT GTE: left tyres were the right
    tyres mirrored in local space -> in game they got the right tyres' mapping (sidewall lettering wrong).
    Returns [(kept, dropped, is_tyre)] for exported EMPTYs/meshes whose local mesh+UVs differ from the kept one."""
    def meshes(o):
        return [o] if o.type == 'MESH' else [c for c in o.children_recursive if c.type == 'MESH' and not c.hide_get()]
    def pts(m):
        uv = m.data.uv_layers.get('UVMap') or m.data.uv_layers.active; vs = m.data.vertices
        if uv is None: return set()
        return {(tuple(round(c, 3) for c in vs[l.vertex_index].co), round(uv.data[i].uv[0], 3), round(uv.data[i].uv[1], 3))
                for i, l in enumerate(m.data.loops)}
    def mats(m): return tuple(sorted(s.material.name for s in m.material_slots if s.material))
    def same(a, b):
        ma, mb = sorted(meshes(a), key=mats), sorted(meshes(b), key=mats)
        if [mats(m) for m in ma] != [mats(m) for m in mb]: return False
        for x, y in zip(ma, mb):
            if x.data == y.data: continue
            px, py = pts(x), pts(y)
            if len(x.data.loops) != len(y.data.loops) or len(px & py) < 0.98 * max(len(px), 1): return False
        return True
    def tyre(o): return any('Tyre' in str(s.material.get('shader_type', '')) for m in meshes(o) for s in m.material_slots if s.material)
    groups = {}
    for o in bpy.data.objects:
        if o.hide_get() or o.type not in ('EMPTY', 'MESH') or (o.type == 'MESH' and o.parent is None): continue
        if o.type == 'EMPTY' and 'object_index' not in o: continue
        groups.setdefault((o.type, o.name.split('.')[0]), []).append(o)
    out = []
    for objs in groups.values():
        if len(objs) < 2: continue
        objs.sort(key=lambda o: o.name); keep = objs[0]
        out += [(keep, o, tyre(o)) for o in objs[1:] if not same(keep, o)]
    return out


load_tags()   # every script sees the tags; the .blend never holds them
