# Sound, effects and active aero

### 7.3 Sound and dialogue
- **Same slot:** copy the stock/pack `EN`/`ENCMP`.
- **Sound from another car (full recipe, TVR):**
  1. Port that car's EN and ENCMP with `port_snd_any.py`: VehicleSound ID = `crc32(lowercase "<slot>_vehiclesound")`, CompetitorSound = `crc32("<slot>_competitorsound")`. Patch the table entry **and** the debug name. Renaming files alone crashed the game.
  2. **MS side too:** the engine GI holds the EN's engine-sound GI IDs at `0x150`/`0x154`; point them at the new EN records. The engine-audio GI (type `951095a6`) takes the source car's content under the host's ID. (`tvr_post.py sound`, `make_tvr_sound.py`.) Without this, the MS points at EN records that no longer exist.
  3. Deeper pitch: lower each Ginsu loop's sample-rate field (`0x20`), e.g. 48000 → 44100 (EN), 24000 → 22050 (ENCMP).
- Engine loops into the stock ENCMP: `make_encmp.py` (600LT).
- **Dialogue:** use the slot's stock VehicleVocabulary (`fix_voc.py`).

### 7.4 Effects
- The user aligns effects empties themselves and may duplicate (nitro/boost) or delete copies. Keep their edits.
- **Count effects at every step** (roots and copies) against the reference.
- To hide a lamp glow: move its copies 5 m under the car. Delete nothing. Leave the headlight beam.
- **Identify effects by position before touching them** (Regera: boost/backfire mistaken for tail glows). Effect IDs are global, not in the bundle.
- `check_chiron.py` / `check_f1gtr.py`: effect roots/copies, missing IDs, Model layouts, entry counts. Point their reference path at the pack mod.

### 7.5 Active aero (moving wing)
- Only slots whose stock car has a moving wing (no new entries):
  - **Carrera GT 329096:** bone `Sensor_007`, VCAnimationBehaviour `A8_84_0A_00`, type 25, one clip. (Stock CGT: `VEH_329096_*.BIN`.)
  - **Veyron 118158:** GI `BB_51_04_00`, type 15, 5 clips × 3 tracks, AnimationList `95_3E_04_00`. **Reference: `references/samples.md` section 12.1.**
  - **CCX 118492 with the CGT rig ported in:** GI `A8_84_0A_00`. **Reference: `references/samples.md` section 12.2.**
- To give a non-wing slot a wing: build on a wing slot, then port (Regera: CGT → CCX).
- Skin the wing (and struts, not housings) to the lift bone in part 1. The wing stays collapsed; the animation lifts it.
- AnimationList: per-clip bone map + rotation block (packed u32; `0xDFF7FDFF` = no rotation). Zero the stock rotations. On the Veyron **game −z ran FORWARD** for the wing bone. `cgtlogic`: type 0x19 with 60/60 mph deploy/retract = one position at every speed.
- Heights look taller in game than in Blender. Make the lift one parameter in the release script. Final: Regera 0.21 m; Chiron 0.142 m.
