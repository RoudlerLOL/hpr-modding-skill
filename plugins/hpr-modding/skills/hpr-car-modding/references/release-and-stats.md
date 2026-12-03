# Release script, stats, camera, porting, verification

## 7. Bundle-side recipes (after export)

One **release script** per car (`release_<car>.ps1`; templates `examples/release_gt1.ps1` + `examples/gt1_post.py`, or `examples/release_chiron.ps1` + `examples/chiron_post.py`). It must stop on any failure and do:

unpack → post-process → pack → One:1 camera → stats → pack → copy EN/ENCMP → checks.

### 7.1 Stats
- Engine GI type `341E835F`. The last 3 floats of its curve are torque (scale them). Redline is in the rev points. **Top speed at `0xB0`, in mph.** Read with `engines2.py`; scale with `buff2.py <ms_bin> <outdir> <name> <engine_gi> <torque_scale> [top_speed]`.
- Aero GI type `45B66DA3`, field `0x58`: set it EQUAL to the engine top speed (user 2026-12-01: GT1/TVR reached 265+ mph; the Apollo copy brings 270 and a higher field lets the car exceed its top speed). Tool: `scripts/bundle/topspeed_scan.py`.
- **Accurate recipe the user likes:**
  - Torque × (real power-to-weight ÷ stock car's power-to-weight), on the stock engine shape. The user sometimes asks for extra on top (F1 GTR: ×1.2 more to reach top speed faster).
  - Real redline and real top speed.
  - **Apollo IE handling:** the 12 handling GIs from a handling donor bundle you like (the author used their own Apollo IE mod, slot 1065267; not included) copied into the car's GIs **paired by type**. Keep the car's own engine and gearbox GIs. Unpack the Apollo bundle first (`unpack_hp.py`), then use the `apollo` step of `f1gtr_post.py` / `gt1_post.py` / `chiron_post.py` with the path pointed at that unpacked folder.
- **Top-speed CAP = the gearbox (user 2026-12-01: GT1/TVR/etc. still reached ~270 mph after the aero fix; the Regera's one-gear box with max rpm = redline and speed = top speed was the only capped car).** Gearbox GI type `660ee8a4`: per gear (shift rpm, ratio, max rpm, speed at max rpm). A last gear with max rpm 0 / speed 0 (or TVR's speed 1000) is uncapped and the car runs to the game limit. Tool `scripts/bundle/gear_cap.py`: k = speed x ratio / max rpm from the car's own top valid gear; last gear ratio = k x redline / top (below the previous gear), max rpm = redline, speed = top; other uncapped gears max rpm = redline, speed = min(top, k x redline / ratio). Every release should do this.
- Gearbox one-gear rebuild only on request (`regera_post.py gear1 <top speed>`).
- Don't chase the "custom downshift effect" again (no effect; the user said leave it).

### 7.6 One:1 camera (every mod)
```powershell
python -I "<skill>/scripts/bundle/swap_one1_cams.py" <VEH_slot_MS.BIN> <camera_gi_dir> <out_dir>
```
Writes the One:1 contents into the car's own two camera GIs, keeping the self-IDs. Nothing added. `<camera_gi_dir>` holds the two camera GenesysInstance files (`.dat`) of the car whose chase camera you want, taken from its unpacked MS bundle (the author used the Koenigsegg One:1 mod's GIs `4B_41_10_00`/`4C_41_10_00`; not included).

### 7.7 Unlocking and porting
- **Lock:** byte `0x08` = `0x10` instead of `0x01` (some locked uploads also carry a `Hash:` note at `0x30`). Set `0x08` back to 01 to unpack/import. Game files (`0001.BNDL`, Steam `VEHICLES`) are also 0x10; restore 0x10 when writing a game file back.
- Bundle format: HPR `bnd2`, resource table of 0x50-byte entries, IDs written `AA_BB_CC_DD`.
- **Port to another slot** (`port_ms_en.py`, `port_ms_only.py`): rename the 3 slot resources (GI `<slot>`, GraphicsSpec `<slot>_1`, GI `<slot>_2`; slot = little-endian u32), patch the self-ID at `0x1C` of both GIs, patch the 3 IDs-table entries, repack.

### 7.8 Verify every release
- `cmp_bundles.py` against the reference: only the expected GIs differ.
- Entry count ≤ reference **per type** (distinct Texture IDs). Effects as expected. Model layouts identical.
- Engine values via `engines2.py`. Camera bytes match the camera GIs you used.
- Steering pivot correct in the exported Skeleton.
- Report what you checked, plus "not tested in game".

### Gearbox: never let it hunt (3-4-3 shifting)
Gearbox GI `660EE8A4`: per gear (downshift rpm, ratio, max rpm, speed at max rpm). The game derives rpm from the speed fields, so the
gears must agree with each other and with the engine redline:
- **Never change a ratio** (an earlier cap made 6th = 5th). The top-speed cap only sets the top gear's max rpm / speed field.
- **When the redline changes, scale every gear's downshift and max rpm with it** (`performance.py --redline` does).
- After every upshift (at max rpm of gear j) the rpm in gear j+1 = speed_j / speed_j+1 x max rpm_j+1 must sit **>= 15 % above gear j+1's
  downshift rpm**, and gear speeds must rise. `gear_cap.py` repairs and prints a `SHIFT check` per upshift; nitro hiding a bounce
  (it only upshifts with nitro) means this margin was too small.
