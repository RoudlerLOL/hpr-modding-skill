# Liveries (fixed race liveries and paintable cars)

Learned from the Ford GT GTE No. 68 build (slot 293191), the first AI-built mod the modder called "genuinely phenomenal" in game.
Its first export looked perfect in Blender and passed the audit, but in game the livery was red/pink, cabin and engine bay white:
the textures were in the bundle, the **UV channels were exported as zero**. Blender renders and the audit are not proof.

## 1. Understand how THIS car's design is authored (before converting anything)
- Compare the source material graphs with a render of the source. For every marking (numbers, sponsors, colour blocks, stripes,
  banners) find: which image it lives in, which UV layer samples it, whether it is baked into the body atlas, a separate decal
  mesh, alpha-cut, or geometry of its own. Write it down in STATUS.md.
  (GTE: the body atlas holds numbers, sponsors and colour blocks; the windscreen banner uses the same atlas on its own geometry.)
- Trace the REAL colour input past Mix/MixRGB nodes: a mask, a normal map or a vertex-colour tint is never the livery
  (`apply_preset.py` follows the colour chain; check its NOTE lines).
- Ask the user: **fixed livery** (the artwork is the car, menu colour does not change it) or **paintable** (palette colour shows
  through). Choose the menu palette separately; a fixed livery must stay visually fixed whatever palette is picked.

## 2. Material
- Livery body faces: `apply_preset.py livery_atlas <material>` - the Huracan Performante's Livery_Wrap values with the wrap sampler
  states of a known-good full-body livery (TVR Cerbera Speed 12, 92_1C_56_B8) and a black lightmap, on the car's OWN atlas.
  `livery` (Huracan BD_E8, its side stripe) is for small livery decals. Never ColourOverride for a livery, never another car's image.
- Remove the source's colour attributes (vertex colours) and neutralise their shader inputs; HPR meshes keep one white `VColor1`.
- Separate decal geometry keeps its own material (badge/decal cut-out); alpha intent of the source is kept.

## 3. UVs - the part that broke in game
- Exactly `UVMap`, `UV2Map`, `UV3Map`, `UV6Map` on every mesh: `fix_uv_layers.py`. Any other layer name (`UVMap.001`, ...) makes the
  exporter treat the whole mesh positionally -> zeroed channels. Livery/wrap/PaintGloss shaders sample UV3Map/UV6Map: they carry the
  UVMap coordinates.
- `check_export.py` runs the exporter's own mesh reader on every textured material and fails on a required channel that comes out
  all zero (`finish_and_export.py` runs it before exporting).

## 4. Verify landmarks, three times
Pick 3-5 recognisable markings (GTE: the No. 68 on nose and doors, the red/white/blue panel edges, the rear-wing lettering, the FORD
banner). Check both sides in the source render, in the build render (`render_check.py --close`), and ask the user to check them in
game. A flat paint colour with surviving fragments of graphics = the livery FAILED, even if the bundle holds the right image.

## Evidence labels (STATUS.md)
Keep them apart: viewport render / audit / exporter probe (`check_export.py`) / re-import of the exported bundle (`bl_import.py`) /
the user's in-game check. After any targeted material change, it is "not confirmed in game" until the user tests again.
