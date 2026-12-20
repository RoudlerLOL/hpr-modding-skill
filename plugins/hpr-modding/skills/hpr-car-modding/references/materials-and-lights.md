## 8. Materials cheat sheet

Full values for every material: `references/materials/huracan_performante.json` and `chiron_super_sport.json`; per-part picks in `references/materials/presets.json`, applied with `scripts/blender/apply_preset.py` (keys = material name → `props` (shader_type + all parameters) + `textures` (image ID, library flag, size)). Regenerate from any blend with `scripts/blender/dump_materials.py`.

**HPR shaders by part**

| Part | Shader | Reference material |
|---|---|---|
| Paint (paintable) | `Vehicle_Opaque_PaintGloss_Textured_LightmappedLights_Wrap` | Huracán `DC_3C_FB_5A` |
| Livery | `..._LightmappedLights_Livery_Wrap` (slot's own paint) | Huracán `BD_E8_D1_71`; F1 `5E_75_D8_69` |
| Carbon | `..._ColourOverride_Livery`, LightMultipliers [1.35,1.35,1,0] | Huracán `2E_67_C6_16`; One:1 values |
| Gloss (piano) black plastic | `..._ColourOverride_Livery`, `mEnvSpecularControls [0.2,0.2,0,0]` (sharp), `mReflectionControls [0.02,1.2,9,0]`, near-black texture | preset `gloss_black` (Aventador SV mod `17_58_43_8B`) |
| Exterior carbon, visible weave | same shader, `mReflectionControls [0.04,0.8,17,0]`, `mSpecularControls [0.1,0.1,170,0.951]`, LightMultipliers [1.35,1.35,1,0], weave sRGB mean 0.08 / std 0.023 | preset `carbon_gloss` (Chiron `D4_6F_87_71` = One:1 `6D_04_5A_84`) |
| Generic trim / 1-bit decals | `Vehicle_1Bit_Textured_NormalMapped_Emissive_AO_Livery` | Huracán `15_9F_88_9D`; One:1 `1A_09_F7_7F` |
| Matte black trim | `Vehicle_Opaque_Emissive_Reflective_AO` | Huracán `57_3B_10_C4` (reflection 0.02, specular 0) |
| Interior | `Vehicle_Opaque_Textured_Phong`, LightMultipliers [1,0.7,0,0] | Huracán `DB_B5_8E_E2` |
| Underside | `Vehicle_Opaque_Textured` | Huracán `8F_19_C9_F4` |
| Windscreen | `Vehicle_Glass_Emissive_Coloured_Singlesided_Wrap`, `mGlassControls [0.04,0.15,2.5,0.25]`, `mGlassColour [0.0003,0.00273,0.00368,1]`. ALL cabin glass. Controls = reflection facing you, reflection cap, falloff, see-through | Huracán `36_73_19_B3` (tint, see-through) + `70_1E_EB_F9` (reflection). `36_73`'s own `[0.05,1,3,0.25]` is a mirror; stock cabin glass caps at 0.1-0.4 |
| Black window borders (opaque; never whole windows) | same shader, `mGlassControls [0.04,0.15,2.5,0]`, colour black | Huracán `70_1E_EB_F9` |
| Headlight glass (clear) | `Vehicle_Glass_Emissive_Coloured` (double-sided), `mGlassControls [0.01,0.2,3,0.78]` | Huracán `C9_71_A5_43` |
| Red tail glass | `Vehicle_Glass_Emissive_Coloured`, colour 0.4 red, **self-illum 0**, `mGlassControls [0.01,0.2,3,0.78]` | Huracán `23_47_00_37` (stock is `[0,1,3,0.4]`, which glows) |
| Lit lamp | `Vehicle_Opaque_Textured_NormalMapped_Emissive_AO`, self-illum ×3–8 | Huracán `1F_1F_51_49`; F1 `D1_30_1A_89` (×8 reverse), `A8_F8_EA_6F` (×5) |
| Housing / plate | `Vehicle_Opaque_Textured_NormalMapped_Reflective_Emissive_AO_Livery` | Huracán `82_36_DF_4C` |
| Tail lamp heightmap | `Vehicle_Rearlights_Heightmap`, LightMultipliers [5,4,0,0] | Huracán `B9_A7_8F_4E` |
| Mirror | `Vehicle_Opaque_Reflective` | Huracán `49_7A_69_73` |
| Badge (greyscale) | `Vehicle_Greyscale_Textured_Normalmapped_Reflective` / CGT `3C_4B_4F_E7` (alpha = brightness) | Huracán `A0_11_A9_F0` |
| Rim / disc / hub | `Vehicle_Wheel_Opaque` (disc: SpecularAndAO = library `1A_25_C4_3C`; **not** the Brakedisc shader without its own spec/blur textures, it glows white) | Huracán `2D_97_F1_AA`; F1 `3B_1D_43_D7` |
| Caliper | `Vehicle_Wheel_1Bit_Alpha_Normalmap` (colour only from `mMaterialDiffuse` ×5: white shows neon) **or** `Vehicle_Wheel_Opaque` with the texture | Huracán `48_96_69_47` |
| Wheel decal | `Vehicle_Wheel_1Bit_Alpha` | Huracán `08_51_C7_08`; F1 `59_2B_DF_72` |
| Tyre | `Vehicle_Tyre`, LightMultipliers [0.8,0.4,0,0] | Huracán `E9_DC_73_D4` |

**Lights**
- LightmapLights channels: **R = brake, G = headlight/running, B = reverse** (colours from `LightmappedLights{Red,Green,Blue}ChannelColour`). One element can do several (Chiron tail bar R+G+B: red, white on reverse).
- Dedicated lamps: own material with a solid 4×4 lightmap (pure G = on with headlights, pure B = reverse, R+G = tail+brake).
- Glow scales with the diffuse: a dark lens glows dimly. Fix with the self-illum multiplier or a lifted texture copy (v^0.1 on the peak channel, hue kept), not plain white.
- A lamp lens with a pattern (ribbed glass) needs its own **lit lamp material** with the lens texture (glass shaders drop the texture and the "normals").
- A taillight that looks red when off needs its own red-tinted copy of the atlas.
- Sync the Blender preview glow nodes (MIX_RGB + Separate RGB) to the channel colours (`fix7.py`), or Material Preview lies.
- **Change only what the user reported.** Unrequested light tweaks made the lights duller every time.

**Known texture IDs**
- Plate texture `10_C3_82_CD`; game-default flat normal `C5_1A_CE_8A`; default lightmap `EB_1B_16_5D`; disc SpecularAndAO `1A_25_C4_3C`.
- Library `66_B5_56_5A` is flat **grey**, not a flat normal.
- **Never generate a flat-normal PNG**: DXT5 turned it into a tilted normal (harsh black/white patches on the Duerta calipers). HPR normals are grey with half alpha (X in alpha, Y in green).

## 9. Lessons that cost rounds (don't repeat)

- **Coplanar duplicate faces** kill lit inserts. Use `scene.ray_cast` with the depsgraph to see which face renders (a plain BVH can return the other in a tie).
- **A lamp half wrong on one side:** compare every face with its mirror twin (`probe_mirror_mats.py`).
- **Importer preview quirks (not export problems):** 1-bit materials preview as BLEND; `_Livery` shaders preview dark; an empty normal sampler wired into the BSDF.
- **Wing renders:** the wing object can be rotated; lift it in world space.
- **Calipers through spokes** in game with < 20 mm clearance.
- **Mirrored culling** of scale −1 wheel parts in Blender looks different left/right; that alone isn't a bug.
- Detailed models go over on Material/Texture counts while the total stays under → atlas small materials.
- Blender 3.6: snapshot `bpy.data.images` before copying in a loop; remove UV layers by name; dedupe names before `libraries.load`.
- **Token hygiene:** never print whole dumps; write to a file and grep. Tag prints (`FIX`, `CHECK`). Reuse scripts. Long jobs in the background, no polling. Keep the car's `STATUS.md` current as you go (template: `references/car-status-template.md`), and when the car is finished add its row to `references/finished-mods.md` (with its key numbers).
