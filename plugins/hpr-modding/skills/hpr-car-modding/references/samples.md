## 12. The three sample MS bundles (reference set)

**These bundles are not included in this skill** (they contain game data). The numbers below are kept as a reference for what finished mods on these slots look like. They were **unlocked** (byte `0x08` = 01, magic `bnd2`), and import/unpack directly. Every number below was read from the bundles themselves on 2026-11-30 (unpack with the packer, throwaway import with `bl_import.py` + a dump). Re-read them yourself before relying on a value for a build.

**Which one to use:**
- **Chiron SS (12.1):** the AI pipeline's finished output on a **stock wing slot** (Veyron rig). Model for: release layout, entry counts, effects with user-duplicated boost, One:1 camera, accurate engine, Veyron active aero.
- **Regera (12.2):** a **ported** car (built on the CGT, moved to the CCX) with the CGT wing rig and a full replacement palette. Model for: porting, CGT-style active aero on a non-wing slot, one-gear gearbox, palette replacement, effects hidden 5 m under the car.
- **Huracán Performante (12.3):** the user's own hand-made mod and the **material reference #1**. Model for: every material value (section 8), wheel shaders with a real blurred brake disc, the user's own effect layout. **Not** a model for the camera (no One:1) or the stats recipe.

**Coordinates:** effect and bone positions below are in the importer's local frame (the `_Graphics` empties are rotated 90° on X): **local y = up, local −z = toward the rear**, x = sideways. Wheel empty positions are world: front at −Y, right wheels at −X with scale −1.

### 12.0 Side by side

| | Chiron SS | Regera | Huracán Perf. |
|---|---|---|---|
| File | `VEH_118158_MS.BIN` | `VEH_118492_MS.BIN` | `VEH_383480_MS.BIN` |
| Slot (stock car) | 118158 Veyron 16.4 | 118492 CCX | 383480 Gallardo Superleggera |
| Size | 4,794,240 | 4,678,272 | 13,160,960 |
| Built by | AI pipeline | AI pipeline (ported from CGT 329096) | the user (older mod) |
| **Entries (distinct IDs per type)** | | | |
| Material | 27 | 25 | 35 |
| Texture | 20 | 16 | 41 |
| Model / Renderable | 10 / 10 | 9 / 9 | 10 / 10 |
| SamplerState | 5 | 4 | 7 |
| GenesysInstance / Definition | 93 / 40 | 88 / 40 | 96 / 40 |
| Wave | 170 | 169 | 212 |
| AnimationList / ConvexHull | 3 / 4 | 3 / 4 | 3 / 4 |
| GraphicsSpec / Skeleton / ControlMesh | 1 / 1 / 1 | 1 / 1 / 1 | 1 / 1 / 1 |
| **Total** | **385** | **370** | **461** |
| **Engine GI** (`341E835F` raw) | `A7_CD_01_00` | `A5_05_05_00` | `68_A1_02_00` |
| Rev points (idle / redline / 3rd) | 1000 / 6700 / 3300 | 1000 / 8250 / 4100 | 1000 / 8500 / 6500 |
| Torque (last 3 curve floats) | 1490 / 1937 / 2384 | 1176.5 / 1788.2 / 2000 | 443 / 601 / 640 |
| Top speed `0xB0` (mph) | 273 | 255 | 218 |
| Aero GI / `0x58` | `A6_CD_01_00` / 276 | `A4_05_05_00` / 270 | `67_A1_02_00` / 231 |
| Palette GI / layout / amount | `C0_45_04_00` / **scheme** / 4 | `B6_F2_06_00` / list / 10 | `6B_F3_06_00` / list / 7 |
| Paint GIs (`65BE08A6`) | 11 | 10 (3 are retyped hosts) | 7 |
| Camera GIs (`301AE6BC` display) | `A0_CD_01_00` + `63_90_04_00`, **both = One:1** | `9E_05_05_00` + `63_90_04_00`, **both = One:1** | `61_A1_02_00` (own) + `63_90_04_00` (= One:1). **No One:1 main camera.** |
| Wing GI (`2615887D`) | `BB_51_04_00` (Veyron rig) | `A8_84_0A_00` (CGT rig) | none |
| AnimationLists | `80_3F_04_00`, `95_3E_04_00`, `9B_D6_0A_00` | `97_84_0A_00`, `9A_84_0A_00`, `9D_84_0A_00` | `0A_D7_0A_00`, `6E_03_07_00`, `99_3F_04_00` |
| Skeleton (bones) | `9A_3E_04_00` (12) | `91_84_0A_00` (9) | `94_3F_04_00` (11) |
| ControlMesh armature | `32_58_05_00` (64) | `A7_84_0A_00` (64) | `6B_03_07_00` (64) |
| Effects roots / copies | 29 / 58 | 29 / 47 | 30 / 53 |
| Driver empty (local) | 0.028, −0.54, −0.08 | 0.001, −0.36, −0.10 | 0.00, −0.44, −0.10 |

Notes on the table:
- `63_90_04_00` is the same shared camera GI in all three; its content equals one of the One:1 camera files. The **car's own** camera GI is the one that tells you whether the One:1 swap was done.
- Colours in menu order (`paint_tool.py list`):
  - **Chiron** (scheme layout, second colour black `1E_46_04_00` on all four): light blue `86_1E_0C_00`, violet metallic `C9_45_04_00`, walnut metallic `1C_46_04_00`, silver `14_46_04_00`.
  - **Regera:** the CCX's red, orange, yellow, blue, purple, green, silver, pearl white, black, plus the shared entry.
  - **Huracán:** green, orange, yellow, white, grey, black, plus the shared entry.
- Texture is counted once per ID (each texture is 2 files when unpacked).

### 12.1 Sample 1: Bugatti Chiron Super Sport → Veyron 16.4 (118158)

**Graphics parts**

| Part | Empty | object_index | renderable_indices | lod_distances | Content |
|---|---|---|---|---|---|
| 0 body | `74_15_C0_A2` | 0 | `[0,0,0,0,0,255,255,0]` | 200/400/600/800/1000 | 1 mesh, 111,515 verts, 22 materials, all on `Sensor_000` |
| 1 moving | `E2_25_C7_D5` | 1 | `[0,0,0,0]` | 200/400/600/800 | 1 mesh, 8,829 verts, 6 materials: wing on `Sensor_001` (4,007 verts), steering wheel on `Sensor_011` (4,822 verts) |

Part 1 keeps the Veyron's **4-slot / 4-LOD** layout. Don't "fix" it to match part 0 (that broke all effects on the Regera).

**Wheels** (16 empties: 4 parts × 4 corners; left = `<right ID>.001`, scale +1; right scale −1)

| Corner | idx | Empty | Part | Material / shader | Slots | Spin |
|---|---|---|---|---|---|---|
| rear | 0 | `B0_65_ED_3F` | tyre (Ø 0.711, w 0.345) | `9A_C1_2B_51` Vehicle_Tyre | `[0,255,0,0,0]` | yes |
| rear | 1 | `BF_19_49_57` | disc (Ø 0.411) | `9A_24_2D_3A` Wheel_Opaque | `[0,255,0,0,0]` | yes |
| rear | 2 | `D7_17_8E_F5` | rim (Ø 0.575) | `34_58_EF_23` Wheel_Opaque | `[0,0,0,0,0]` | yes |
| rear | 3 | `5E_AE_64_B4` | caliper | `46_4A_D9_AD` Wheel_Opaque | `[0,255,0,0,0]` | **no** |
| front | 8 | `FE_E7_F1_BE` | tyre (Ø 0.681, w 0.302) | Vehicle_Tyre | `[0,255,0,0,0]` | yes |
| front | 9 | `FC_E7_BB_EC` | rim (Ø 0.552) | Wheel_Opaque | `[0,0,0,0,0]` | yes |
| front | 10 | `E6_50_85_61` | caliper | Wheel_Opaque | `[0,255,0,0,0]` | **no** |
| front | 11 | `81_6A_B6_97` | disc (Ø 0.428) | Wheel_Opaque | `[0,255,0,0,0]` | yes |

Left wheels are idx 4–7 (rear) and 12–15 (front). **The part order differs front vs rear** (rear: tyre, disc, rim, caliper; front: tyre, rim, caliper, disc). Wheel centres: rear ±0.828, 1.42, 0.321; front ±0.853, −1.29, 0.307 (world).

**Skeleton `9A_3E_04_00`** (12 bones, local heads): `Sensor_000` root; `Sensor_001` (0, 0.688, −1.596) = **wing lift bone**, children `_002`, `_003`; `Sensor_004`–`_006` rear; `Sensor_007`–`_009` front; `Sensor_010` (0, 0.801, 1.211); `Sensor_011` (0.389, 0.715, 0.471) = **steering bone**, head moved to the steering-wheel centre.

**Effects** (29 roots / 58 copies): boost `577179` on **4 roots × 4 copies = 16** at the exhaust (−0.434/0.439, 0.27–0.37, −2.387): the user duplicated these, vanilla has 8. Lamp glows `577176` (4 roots × 2), `577178` (4 × 2) and `577174` are hidden at local y = −5 (5 m under the car). Every other effect is at its stock place.

**Bundle side:** Apollo handling GIs, accurate engine (above), One:1 camera, stock Veyron EN/ENCMP, wing lift 0.142 m with the CGT-style single-position logic (`BB_51_04_00` type 0x19, 60/60 mph). Release script pattern: `examples/release_chiron.ps1` + `examples/chiron_post.py`.

### 12.2 Sample 2: Koenigsegg Regera → CCX (118492)

**Graphics parts**

| Part | Empty | object_index | renderable_indices | lod_distances | Content |
|---|---|---|---|---|---|
| 0 body | `DF_3B_C7_ED` | 0 | `[0,0,0,0,0,255,255,0]` | 200/400/600/800/1000 | 1 mesh, 120,021 verts, 20 materials, `Sensor_000` |
| 1 moving | `49_0B_C0_9A` | 1 | `[0,0,0,0]` | 200/400/600/800 | 1 mesh, 4,267 verts, 5 materials: wing on `Sensor_007` (2,259), steering wheel on `Sensor_008` (2,008) |

**Wheels:** order **tyre, rim, disc, caliper** front and rear. All slots `[0,0,0,0,0,255,255,0]`.

| Corner | idx | Empty | Part | Material | Spin |
|---|---|---|---|---|---|
| rear | 0 | `56_43_AD_86` | tyre (Ø 0.715, w 0.352) | `9A_C1_2B_51` Vehicle_Tyre | yes |
| rear | 1 | `F4_0E_5E_42` | rim (Ø 0.562) | `AB_B6_55_E4` Wheel_Opaque | yes |
| rear | 2 | `11_CC_9C_FD` | disc (Ø 0.38) | `32_DA_03_27` Wheel_Opaque | yes |
| rear | 3 | `0F_95_60_69` | caliper | `EB_4D_D4_9B` Wheel_Opaque | **no** |
| front | 8 | `CB_4F_AD_A4` | tyre (Ø 0.676, w 0.284) | Vehicle_Tyre | yes |
| front | 9 | `AB_EC_02_B2` | rim (Ø 0.542) | Wheel_Opaque | yes |
| front | 10 | `11_CC_9C_FD.002` | disc | **same disc Model as the rear** | yes |
| front | 11 | `94_61_AF_87` | caliper | Wheel_Opaque | **no** |

The disc Model is **shared front/rear** (`11_CC_9C_FD` with `.001`–`.003` empties). Wheel centres: rear ±0.807, 1.424, 0.362; front ±0.833, −1.234, 0.342.

**Skeleton `91_84_0A_00`** (9 bones, the CGT's): `Sensor_000` root; `Sensor_001`/`_002` rear; `Sensor_003`/`_004` front-centre; `Sensor_005`/`_006` front corners; `Sensor_007` (0, 0.878, −1.9) = **wing lift bone**; `Sensor_008` (0.314, 0.713, 0.319) = **steering bone**.

**Effects** (29 roots / 47 copies): boost `577774` on 4 roots × 2 at the exhaust (±0.42, 0.273, −2.08). Lamp glows `577770` (4 × 2), `577772` (3 × 1), `577834` (1 × 2), `577771` hidden at y = −5. 14 glow copies hidden in total.

**Bundle side:** built and exported on the **CGT slot 329096**, then ported to 118492 (`port_ms_en.py`); CGT wing rig `A8_84_0A_00` (type 25, one clip), wing lift 0.21 m; full CCX palette + paints written in place over the ported ones (`regera_post.py palette9`, 10 slots); one-gear gearbox (`regera_post.py gear1 <top speed>`; gearbox GI `A6_05_05_00`, type `A4E80E66` display, 368 bytes, count at `0x48` = 2 = N + 1st); Apollo handling; One:1 camera. Release script: `scripts\regera\release_regera.ps1`.

### 12.3 Sample 3: Lamborghini Huracán Performante → Superleggera (383480)

**Graphics parts**

| Part | Empty | object_index | renderable_indices | lod_distances | Content |
|---|---|---|---|---|---|
| 0 body | `DB_B1_4F_1B` | 0 | `[0,0,0,0,0,255,255,0]` | 200/400/600/800/1000 | 1 mesh, 121,497 verts, 29 materials, `Sensor_000` |
| 1 steering | `EB_BD_DA_4E` | 1 | `[0,0,0,0,0,255,255,0]` | 200/400/600/800/1000 | 1 mesh, 4,171 verts, 4 materials, all on `Sensor_010` |

No moving aero: part 1 is the steering wheel only, and this slot's part 1 uses the **8-slot / 5-LOD** layout.

**Wheels:** order **tyre, caliper, rim, disc** front and rear. All slots `[0,0,0,0,0,255,255,0]`.

| Corner | idx | Empty | Part | Material / shader | Spin |
|---|---|---|---|---|---|
| rear | 0 | `1B_24_C4_DB` | tyre (Ø 0.662, w 0.32) | `E9_DC_73_D4` Vehicle_Tyre | yes |
| rear | 1 | `0A_8C_8E_16` | caliper | `48_96_69_47` Wheel_1Bit_Alpha_Normalmap | **no** |
| rear | 2 | `D7_BF_F9_9B` | rim (Ø 0.536) | `2D_97_F1_AA` Wheel_Opaque | yes |
| rear | 3 | `6E_13_EF_0C` | disc (Ø 0.376) | `2A_23_E8_8B` **Wheel_Brakedisc_1Bit_Blur_Normalmap** | yes |
| front | 8–11 | `0A_05_73_5D`, `7B_A5_D4_8D`, `1F_1C_99_30`, `EA_56_79_CF` | same order (tyre Ø 0.652 w 0.26, rim Ø 0.539, disc Ø 0.391) | same materials | same |

This is the one sample using the **real Brakedisc shader**: it works here because the disc has its own spec/blur textures. Without them, use Wheel_Opaque (section 8). Wheel centres: rear ±0.815, 1.41, 0.346; front ±0.84, −1.25, 0.32.

**Skeleton `94_3F_04_00`** (11 bones): `Sensor_000` root; `Sensor_001`/`_002` (±0.53, 1.014, −1.218); `Sensor_003`/`_004` rear; `Sensor_005`/`_006` front; `Sensor_007`/`_008` front-centre; `Sensor_009` (−0.005, 1.086, −0.643); `Sensor_010` (0.412, 0.695, 0.508) = **steering bone**.

**Effects** (30 roots / 53 copies): the user's own layout, with stock-range IDs `889016`–`889030` plus a few older ones (`459632`, `459633`, `487125`). Hidden effects are moved to **local y = 10000**, not −5: that's the user's older method. Use −5 m for AI builds.

**Materials:** all 35 are in `materials\huracan_performante.json` (names, shader types, every parameter, texture IDs and sizes). Section 8 lists the ones to copy per part.

### 12.4 Reading any bundle the same way

```powershell
$bl = "<path to Blender 3.6>\blender.exe"; $s = "<skill>\scripts"
```
```powershell
& $bl -b --python "$s\blender\bl_import.py" -- "<your VEH_<slot>_MS.BIN>" "<scratch>\ref_<slot>.blend"
```
```powershell
& $bl -b "<scratch>\ref_<slot>.blend" --python "$s\blender\dump_hpr.py" -- "<scratch>\ref_<slot>_dump.txt"
```
For the bundle side, unpack with the packer (`unpack_bundle_hp(bin, outdir, 'hpr', 'IDs')`, see `scripts/bundle/cmp_bundles.py` for the mocked-`bpy` loader), then `engines2.py <unpacked>` and `gi_types.py <unpackedA> <unpackedB>`. The scratch import is disposable: delete it when done.
