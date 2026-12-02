# Reference bundles: what to build from

Every build starts from the **slot's own bundle**: the stock `VEH_<slot>_MS.BIN` from the game (copy it out and unlock it), or a finished mod that already sits on that slot. Never treat an old saved `.blend` as the reference: re-derive everything from the `.BIN`.

| Need | How, from `VEH_<slot>_MS.BIN` |
|---|---|
| Skeleton, bones, wheel empties + indices + part order, part slot layouts, LOD distances, effects, collection structure, stock material values | Throwaway import: `blender -b --python scripts/blender/bl_import.py -- <MS.BIN> <scratch>\ref_<slot>.blend`, then `dump_hpr.py` / `summ.py` / `effects_dump.py` on it. Use it as the skeleton/wheel/effects base of the pre-ID file. |
| Unpacked GIs (engine, aero, handling, palette, paints, cameras, AnimationList) | `python -I scripts/bundle/unpack_hp.py <bin> <outdir>` |
| Entry-count ceiling | Count entries **per type** in the unpacked stock bundle (distinct Texture IDs: each texture is 2 files). Your mod must stay at or below it. |
| Effects baseline | Count roots and copies in the import. |
| Model slot/LOD layout | From the import. Keep it exactly. |
| Stock sound (`EN`/`ENCMP`) | Copy the slot's stock files when the mod keeps the stock sound. |
| Stock engine values | `python -I scripts/bundle/engines2.py <unpacked>` |

**Using a finished mod as the reference** (yours or someone else's, with permission):
- It must be **unlocked** (byte `0x08` = `01`; set it back from `0x10` on a copy).
- Its GIs (engine, handling, palette, camera, wheel physics) are already changed, so `cmp_bundles.py` against it shows those as differences. That's expected.
- Its entry counts are a safe ceiling only if it was built without adding entries. Older hand-made mods may differ from stock: they work in game, so you can still use them as a ceiling, but say so.
- The user may have edited its effects (duplicated boost, deleted copies). Report the stock count as well.

**Moving wing:** only slots whose stock car has a moving wing can get one (see `sound-effects-aero.md`). For any other slot, build on a wing slot and then port the car (`scripts/bundle/port_ms_en.py`).

`references/samples.md` describes three finished mods in full (Chiron SS on the Veyron, Regera on the CCX, Huracán Performante on the Superleggera): what "normal" looks like for layouts, counts, effects, cameras and wing rigs.
