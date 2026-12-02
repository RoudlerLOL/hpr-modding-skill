"""Make every car texture exportable (in place): power-of-two size, saved as PNG in textures\\build, hex-ID name.
Usage: blender -b <build.blend> --python prepare_textures.py -- [--textures <dir>] [--max 2048] [--save]
For each image used by an HPR material that is not a game-library texture: unpacks/reads it, resizes it to the nearest
power of two (4..--max), saves it as <ID>.png in the textures folder and points the image there. Normal maps found in a
COLOUR slot are taken out (GUARD lines) - a normal map is never a colour texture. Back up first."""
import bpy, os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hpr_common as H

pos, flags = H.args()
MAX = int(flags.get('--max', 2048)) if isinstance(flags.get('--max'), str) else 2048
tdir = H.texture_dir(flags)
pot = lambda n: max(4, min(MAX, 2 ** round(math.log2(max(n, 1)))))
done = {}
for m in bpy.data.materials:
    if not m.users or not m.get('shader_type') or not m.node_tree: continue
    for n in m.node_tree.nodes:
        if n.type != 'TEX_IMAGE' or n.image is None or n.image.get('is_shared_asset'): continue
        im = n.image
        if n.name in H.COLOUR_SLOTS and H.is_normal_map(im, m):
            print('GUARD %s: normal map %s removed from colour slot %s' % (m.name, im.name, n.name)); n.image = None; continue
        if im.name in done: continue
        w, h = im.size
        if not w or not h: print('ERR %s: image %s has no pixels (missing file?)' % (m.name, im.name)); continue
        nw, nh = pot(w), pot(h)
        if (nw, nh) != (w, h): im.scale(nw, nh)
        if not H.HEX.match(im.name): im.name = H.new_hex_id()
        path = H.save_png(im, tdir)             # writes the (resized) pixels to <ID>.png
        if im.packed_file: im.unpack(method='REMOVE')
        im.filepath = path; im.reload()
        done[im.name] = (w, h, nw, nh)
        print('TEX %s %dx%d -> %dx%d %s' % (im.name, w, h, nw, nh, os.path.basename(path)))
print('TEX prepared %d textures in %s' % (len(done), tdir))
H.save(flags)
