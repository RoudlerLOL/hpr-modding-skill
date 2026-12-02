# Style preferences (copy to `HPR_PREFERENCES.md` next to your car projects and edit)

The skill reads `HPR_PREFERENCES.md` from the car's folder or its parent folder. Without one, it uses these defaults: the style of the author's finished mods. Delete any line you don't want.

## Stats
- Accurate stats only: real power-to-weight (torque × real/stock ratio on the stock engine shape), real redline, real top speed.
- Aero `0x58` = engine top speed, gearbox capped at the top speed.
- Handling donor: <path to an unpacked bundle whose handling you like, or "stock">

## Camera
- Chase camera on every mod from: <path to a folder with two camera GI .dat files, or "stock">

## Look
- Materials: Huracán Performante values first, then Chiron (presets in `references/materials/presets.json`).
- Windscreen dark, windows visibly glass, black trim matte, grilles dark, mirrors Huracán.
- Rims black unless the model's colour is wanted (ask).
- Tyres: the model's own, with a motion-blurred texture.
- Lights: the model's own lamp textures lifted; headlights G ×5, tail/brake R+G ×5, reverse B ×8; indicators, repeaters and plate lights unlit.
- Lamp glow effects: keep all of them.
- Plate: own 0.30 × 0.15 quad on game plate texture `10_C3_82_CD`; race cars without a recess get no plate.
- Liveried cars: livery only (no paintable variant).

## Working style
- Keep messages short. EEVEE renders, labelled.
- Back up before every scripted change.
