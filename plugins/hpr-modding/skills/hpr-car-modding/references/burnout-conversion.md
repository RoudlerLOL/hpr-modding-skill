# Converting a Burnout Paradise Remastered car into an HPR slot

Use for Burnout car builds, retries and fixes: PCPD police cars (`... CopCar`), racers and their liveries.
This is its own pipeline (`scripts/burnout/`): it does not use the normal `.blend` pipeline or its presets. Every material is a copy of a
stock HPR material. Around 24 cars were converted with it in late 2026. The siren, plate and driver rules below are newer than those cars.

## What is needed
- Blender 3.6 with DGIorio's HPR add-ons, the Criterion helpers, and **DGIorio's Burnout importer** (`import_bpr_models.py` + `BurnoutParadise\BPR_Library_PC\`).
- Your own installed copy of Burnout Paradise Remastered.
- A folder of stock HPR files: `VEH_<slot>_MS/EN/ENCMP.BIN` of the target slot, plus `VEH_383641_MS.BIN` (stock Charger Police: it
  supplies any material role the slot lacks).
- Paths: the scripts look in the usual places. Otherwise set `HPR_BLENDER` (blender.exe), `HPR_ADDONS_DIR`, `BURNOUT_DIR` (the BurnoutPR folder).

## Ask first
Burnout car, HPR slot (`slot-ids.md`; cop -> police slot, racer -> racer slot, close in size and wheelbase), cop or racer. Use a fresh
output folder. Leave unrelated cars and installed game files alone.

## Run it
```powershell
python -I scripts/burnout/batch_cars.py "<out_root>" "<stock folder>" "529453:HAWKER" "380028:XASBCB1:racer"
```
- Cop: `<slot>:<word from the Burnout name>`. Racer: `<slot>:<exact Burnout code>:racer`; add `:clearred` to make red livery parts paintable.
- Codes: after one batch run, `bp_find.py <largest .dat in <out_root>\_cache\bp_vlist> "<BurnoutPR>\VEHICLES" <NAME>`.
- Several minutes per car: run it in the background. A failed car logs `FAILED` in `batch_log.txt` and the batch moves on.
- Per car: `<out_root>\<slot>_<Name>\` with `PCPD_<slot>.blend` (the file to edit), `backup_your_IDs\`, `work\` (imports, renders `r*.png`)
  and `INSTALL_VEHICLES\` (the three files to install).

Order: find car, wheel and engine -> import stock slot + Burnout car -> map materials -> build -> rim cut-outs -> window frames -> brakes ->
glass -> driver (first placement) -> ride height -> livery -> IDs -> export + verify -> preview -> sound + verify -> stage.
**The batch does not finish the plate lighting or prove the driver position.** Do both checks below on every car.

## Firm rules
1. **No Burnout data in an HPR bundle** (it crashed the game). Only geometry, UVs, normals, textures and the Gnsu20 sound loops come from Burnout.
2. **Never more resource entries than the stock slot** on any type.
3. **No Wrap shaders.** They draw through the second UV set.
4. UVs move by whole tiles **by face centre**; UVMap, UV2Map and UV3Map are identical.
5. **Never resize wheels.** Ride height = moving the wheel locators only.
6. **Racers:** the body is pure paint; the livery is a 1.5 mm non-paintable overlay. Test with a contrasting paint colour.
7. **Cops:** the livery stays on the body; transparent areas are filled with PCPD navy.
8. Retry from the original source, never from an already recoloured lightbar. **Never rebuild a car the user has edited**: back up, then fix in place.
9. Move the old export folder away before exporting again; never run two exports into one folder.

## Sirens: preserve them
Keep the source lightbar exactly: lens and housing colours, red and blue where the source has them, side assignments, asymmetric details,
geometry, UVs and artwork. Never impose a colour by side, mirror, symmetrize, darken, recolour, graft or move it, and never borrow another car's
siren glass. Leave siren audio, flash timing, effect positions and channels alone. Change one siren feature only when the user asks for exactly that.
Faces of the source bar get the role `SOURCE_BAR` with their own texture. A missing atlas stops the build: report it, don't invent one.

## Licence plate
The stock HPR plate is the lighting reference: subtle, shaded emission. Keep the artwork, readable lettering, normal detail, AO, edge shadows
and light falloff. Use the donor's plate shader, lightmap and matching UVs where they fit (`steal_plate.py`, then `make_ids.py`). Isolate a plate
baked into the body atlas before adding emission, so the body and bumper stay unlit. Never a full-bright colour, constant glow or solid emissive
rectangle. Compare close-ups with a stock plate in daylight and darkness, lights off and on; record the states you could not check.

## Driver position
Check it on **every** car, retries included. The batch places the driver from the body box: provisional.
- Find the real seat and steering wheel (left- or right-hand drive). Keep the stock driver's offset relative to the steering centre.
- `scripts/blender/place_driver.py -- --reference <stock slot .blend> --check` works when the steering wheel is skinned; otherwise measure the cabin.
- Look from the front and the side: centred in the seat, facing forward, reaching the wheel, clear of roof, glass, dashboard and doors.
- Check again on the re-imported MS bundle, and after any wheelbase, scale, ride-height or interior change. Can't verify? Say so and name the in-game check.

## Effects
The batch keeps every effect at its stock position; the user places them. After they save: move `export\` away, run
`export_only.py -- <folder> fx` (without `fx` the exporter keeps the stock effects), then `verify_export.py`.
`place_effects.py` **must** get `driver` as its third argument: without it, it moves the effects, sirens included.

## Material roles
| Burnout shader contains | HPR material (copied from the slot) |
|---|---|
| `PaintGloss` | livery paint, one material per Burnout paint texture |
| `CarGuts` | interior |
| `Window` | glass; faces beyond 0.95 m sideways = mirror |
| `Decal_Textured_EnvMapped`, `Light_Textured` | lamp (front G, rear R); amber front lenses are never lit |
| `PoliceLights`, lightbar faces | `SOURCE_BAR`: source texture and UVs kept |
| `Chrome` / `PlasticMatt`, `BodypartsSkin` / `GreyScale_Decal` | chrome / plastic / 1-bit decal |

Wheels: rim and tyre from Burnout, disc and caliper from the stock slot, 15 mm behind the spokes. Sound: only the Gnsu20 loops of the slot's
four Ginsu resources are replaced; the engine comes from the cop's base car.

## Checks before handing it over
- Build: `datablocks still carrying Burnout properties: []`; `SOURCE_BAR` present on cops.
- `verify_export.py`: `burnout-or-wrap shaders: []`, paint UV3 inside 0..1 (a flat placeholder texture of 64 px or less may go outside). `verify_sound.py`: `problems=0` for EN and ENCMP.
- Entry counts per type not above stock. Re-import the MS and compare the lightbar's artwork, colours and left/right layout with the source.
- Look at the renders yourself: wheels in the arches, brakes behind the spokes, glass see-through, lamps off when off.
- Report what was checked plus "not tested in game". Renders can't prove flashing, sound or game lighting.

## Fixing a delivered car
`blender -b <file> --python scripts/burnout/<script>.py -- <args>`; each script's header lists its arguments.

| Problem | Script |
|---|---|
| Brakes poke through or sit too deep | `reseat_brakes.py` (`refix_batch.py`: cops only, reseat + livery + export + verify) |
| Slot paint shows through a cop livery | `bake_cop_livery.py` |
| Racer overlay is black | `overlay_uv_fix.py` |
| Faces one UV tile off | `patch_uv_centre.py` |
| Tinted rims | `recolour_rims.py <grey 0..1>` |
| Opaque glass | `post_fix.py` |
| Body too high or low | `ride_height.py <donor.blend>` |
| Burnout data left in a file | `audit_bpr.py` |
