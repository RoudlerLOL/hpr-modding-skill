# Converting a Need for Speed Most Wanted (2012) car into an HPR slot

Evidence: one car, MW12 Gallardo LP570-4 Spyder Performante (1085633) -> slot 383249, December 2026. Import, build, AUDIT PASS and
renders are done. **Not exported, not tested in game.** The export is the normal `finish_and_export.py` step, untried on an MW12 car.
Worked scripts: `examples/mw12_gallardo/`. They are for THAT car (its material IDs, paths, boxes): copy them into the new car's
`scripts\` folder and change them there. Everything else is the normal pipeline in SKILL.md.

## What is needed
- `VEH_<MW12 id>_HI.BNDL` from the user. **The game library has no car bodies**, only wheels, collision, shaders and textures.
  Livery mods often contain the whole HI bundle. Without the file, stop and ask for it. Never swap in another car.
- `NFS-MW2012-Import-Export-Tools.zip` (the MW12 add-on; nothing has to be installed) and `NFSMW2012_Library.zip`.
- IDs: the MW12 id is not the HPR slot id. HPR slots are in `slot-ids.md`.

## Steps
1. **Library files:** `python -I scripts/mw12/extract_library.py <NFSMW2012_Library.zip> <lib folder> "NFSMW_Library_PC/(?!VEHICLES/)"`
   (or use the unpacked library). It leaves out the 120,000 VEHICLES files.
2. **Import:** `<blender 3.6> -b --factory-startup --python-exit-code 9 --python scripts/mw12/import_mw12.py -- <BNDL> work\mw12_import.blend
   <add-on zip> <lib folder>`. "failed to open texture X" = extract `X` too and import again, or the part comes out without its texture.
3. **Render and identify** every material (MAT lines + renders), then write the tables in `prep_mw12.py`:
   `BODY`/`WHEEL` (MW12 material -> plain name), the texture list and the body object's name. It makes `<Car>_as_sent.blend`: LOD0 only,
   Principled materials, PNG textures; the MW12 driver, collision and effects are dropped.
4. Copy to `<Car>_aligned.blend`, `align_to_wheelbase.py`, empty build file, `create_structure.py`, `build_<car>.py`, `map.json`,
   then the rest in the order of `pipeline.sh`. A whole rebuild takes about a minute, so fix a script and rebuild instead of patching the .blend.
5. Audit and `render_check.py --close`, compare with renders of the MW12 import. Then SKILL.md step 13.

## MW12 facts (measured on the Gallardo)
- Same axes and units as HPR: front -Y, metres. Same wheel mirroring: one mesh, left scale +1, right scale -1.
- Wheel parts by `object_index % 4`: MW12 0 tyre, 1 disc, 2 rim, 3 caliper. HPR slot 383249: 0 tyre, 1 rim, 2 disc, 3 caliper.
  Check the slot's own order.
- **Vertex colours are baked shading.** HPR's `VColor1` must be white, so drop them; floor and wheel arches then turn too light: darken their texture (x0.35).
- **Vertex weights must be cleared** (`ob.vertex_groups.clear()`). MW12 uses the same `Sensor_xxx` names for other bones: its `Sensor_008`
  is not HPR's steering bone, and 675 body vertices would have been tied to the steering wheel. `skin_build.py` skips vertices that already have weights.
- **Body paint is a flat livery texture** (purple here): give those faces the normal `paint` preset. Dark areas of it are black trim.
- **Stripes** are on the same colour: cut them out with alpha, put real paint underneath, lift the decal 1.5 mm.
- **Badges:** chrome and gold are in the specular map. Colour = max(diffuse, specular), alpha from the diffuse.
- **Lamps have no colour texture** (dark plastic + specular + light mask). Light mask: R/alpha = tail and brake, G = headlight/running light.
  Build the lamp colour from it and split lit faces from the housing by sampling the mask per face.
- Tail and brake were one element here: `taillight_red:RG` (the audit warns; that is fine). The amber spot in the headlamp is the real indicator bulb.

## Traps (each one happened)
- Part and wheel empties from `create_structure.py` are **rotated**: transform mesh data by the empty's inverse matrix, or the body lies on its side
  and the glass, mirror and exhaust finders pick the wrong faces.
- Blender 3.6: never `Mesh.flip_normals()` on a copied mesh (copies share memory, other copies' UVs get scrambled). Mirror with bmesh into a new mesh.
- A material created by name with `materials.new()` has no texture: the preset makes it flat grey (steering wheel). Copy the source material.
- Front wheel height = the stock empty's height, or the stock tyre floats. Rim, disc and caliper are centred on that same empty.
- `fit_stock_tyres.py` leaves reference names: run `share_tyre_ids.py` after it (new IDs, left and right share one mesh).
- Steering wheel = its own part 1: run `steer_part.py` after `skin_build.py` (which then prints "ERR STEER no steering wheel found by name";
  expected here), then `place_driver.py`. Its DRV CHECK must be within 10 cm.
- Curved bumper: `make_plate.py` follows one facet and the plate sits crooked. `level_plate.py` straightens it and finds the closest height.
