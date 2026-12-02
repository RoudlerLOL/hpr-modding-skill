# Blender structure and the pre-ID build

## 5. Blender structure the exporter expects

- **Main collection** `VEH_<slot>_MS` (custom prop `resource_type = GraphicsSpec`), children: `<slot>_Graphics`, `<slot>_Wheels` (`WheelGraphicsSpec`), `_Skeleton`, `_ControlMesh`, `_Effects`, `_Driver`.
- **Empties** carry `object_index`, `renderable_indices` (e.g. `[0,0,0,0,0,255,255,0]`) and `lod_distances`. Wheel empties also carry `placement` (`frontleft`/…) and `spinnable`.
- **Meshes** carry `renderable_index`, `is_shared_asset`, `flags0`/`flags1`, `object_center`/`object_radius`; UV layers `UVMap`/`UV2Map`/`UV3Map`; a `VColor1` CORNER BYTE_COLOR layer.
- **Right wheel empties have scale −1.** Left wheels are `<right ID>.001` empties sharing the right meshes. The exporter takes the wheel Model ID from the empty's name, so **left wheels ARE the right wheels mirrored**: text on tyres/rims/calipers reads backwards on the left. Separate left meshes would need new Model entries (not allowed). Format limit, same as vanilla.
- Wheel part order varies by car (Duerta: 0 tyre, 1 rim, 2 disc, 3 caliper; Huracán: 0 tyre, 1 caliper, 2 rim, 3 disc). Read it from the reference. Some cars share one disc Model front/rear (Viper `AF_2C_0D_00`).
- **Part 1** is the steering wheel on the steering bone (`Sensor_007` on F1/CGT, `Sensor_009` on Viper/959), plus active-aero parts on the lift bone. On the Veyron, part 1 is nose/hood/wing.
- **Exporter rejects:** non-hex names, `.001` names on materials/images, untriangulated faces, faces without a material, > 65,535 vertices per material (split it, e.g. `GT_Livery` + `GT_LiveryB`), non-power-of-two or < 4×4 textures, gaps/duplicates in indices, missing wheel placements.
- **Exporter behaviour:** PNG → DDS (diffuse becomes DXT5); material custom props override shader defaults; an **empty texture slot uses the game default** (flat normal `C5_1A_CE_8A`, lightmap `EB_1B_16_5D`); it **rewrites the wheel physics** (GI type `BB3EADD6`) from the wheel empties; it ignores `blend_method`; texcoords are half-float, so shift UVs on big tile offsets back near 0..1 by whole tiles; for `mGlassColour`/diffuse it may fall back to the preview node colour, so **set values explicitly**; it reads the steering pivot from `bone.head_local`.

## 6. Build recipe (pre-ID)

1. **Import the slot's reference bundle** (throwaway import, section 4) and record: part slot layouts, skeleton bones (steering, wing), wheel object indices and part order, effects count, entry counts per type. Compare with the closest sample in section 12 so you know what "normal" looks like.
2. **Inspect the source:** `inspect_src.py`, then a false-colour material/island render (`render_src.py false`, `lamp_false.py`). Watch for:
   - Scale. Sketchfab/AC rips are usually real size, front at −Y. Some are not (Agera R ~2.5×, Bolide wrong): check against real dimensions.
   - **Mapping nodes** on livery/paint materials: bake them into the UVs.
   - A vertex-colour tint (red `Col` is common). True colour = material × vertex colour; set `VColor1` white and compare every paint part.
   - Wheels fused into one mesh, lamps sharing one atlas, wing fused into the body, blur meshes (`blur_rim`, `blur_lip`): drop the blur meshes.
   - Inner glass duplicates: drop back-to-back copies with a ray test (300+ per car is normal).
   - **Details printed INTO the glass texture** (frit, stickers, logos): glass shaders show no texture, so add a 1-bit cut-out decal layer 1.5 mm outward (`fix_tvr_glassdecals.py`).
3. **Write `build_<car>.py`** from the newest one (`examples/build_gt1.py`). It should:
   - scale/place by axle midpoint on the reference axles, then set the track to the arch lip
   - assign materials per face (`choose()`)
   - split the wheels into tyre / rim / disc / caliper; **wheel decals (rim lettering, centre nut, caliper badge) go INTO the wheel meshes** on wheel shaders, not the body
   - calipers ≥ 20 mm clear of the spokes (measure spokes only)
   - part 1: steering wheel on the steering bone, **bone head moved to the wheel centre**
   - lamps: per-lamp materials with their own lifted textures and solid lightmaps
   - plate quad (if any)
   - glass **per whole connected panel** (a side window is never windscreen)
   - re-set custom normals from the source (rims often 30–50° off)
   - remove coplanar duplicates and `.001` names; ≤ 65,535 verts per material
   - **keep entry counts per type ≤ reference**: pack many tiny materials into one atlas (`fix_gt1_cockpit_atlas.py`, 2048 atlas of 256 px cells)
4. **Check before sending:** `validate.py` (missing UV2/UV3 on game tyres is normal); `facing.py` or `caliper_cull_view.py` (calipers often face inward; make discs and calipers double-sided with loop normals along each face); `coplanar.py` over lights/decals; `render_build.py` EEVEE views, 2–4 per fix, looked at by you first.

### 6.1 After EVERY ID save (it breaks two things every time)
1. **The steering bone is reset** to the stock position → the wheel flies around a far pivot in game. Move it back.
2. **Library texture names come back byte-reversed** (`89_20_8C_6D` → `6D_8C_20_89`). The exporter looks them up by name in the library. Rename them back.
3. Effects: count roots/copies; the ID pass has **lost** copies before. Restore from the reference with the same names.

`fix_gt1_postid.py` and `fix_tvr_steerbone.py` do 1 and 2.

### Exporter messages that are expected (don't "fix" them)
- `WARNING: number of textures (n) on material X is different from the m required by the shader` - a sampler was left empty on
  purpose (e.g. an RGB normal map removed); the exporter writes the game default there.
- `WARNING: file C5_1A_CE_8A already exists ... Replacing it` - the game's default flat normal being added for those empty slots.
- `muResourceEntriesCount does not match the number of resource entries` - informational.
A real problem is an `ERROR:` line, an exception, or `EXP RESULT {'CANCELLED'}`.
