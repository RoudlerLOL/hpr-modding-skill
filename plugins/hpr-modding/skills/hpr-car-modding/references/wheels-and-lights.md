# Wheels and lights: telling the parts apart

Run both tools on the **source** model (`<Car>_as_sent.blend`) before writing `build_<car>.py`. Both are read-only, write a JSON file, and render a check image. **Look at the renders, fix any wrong class in the JSON, then build from the JSON.** The classes are heuristics; the render is the truth.

## Wheels: `scripts/blender/classify_wheels.py`
```
blender -b <source.blend> --python classify_wheels.py -- work\wheels.json --render renders\wheels
```
- Finds each corner from the tyre (the largest square island in Y/Z, outboard and low): centre, radius R and the tyre's outer face. Override the centres with `--axles fy,fz,ry,rz` if detection fails (wrong scale or orientation: fix those first).
- Works per **island** over every mesh, so wheels fused into one mesh, or fused into the body, still split.
- Rules, in order:

| Class | Rule |
|---|---|
| tyre | outer band: reaches past 0.9 R, nothing inside 0.55 R |
| decal | alpha material (blend/clip/hashed) or a decal/logo/badge material name |
| caliper | thick partial arc (≤ 180°), between 0.2 R and 0.85 R, **inboard of the spokes** |
| disc | full flat annulus facing sideways, < 6 cm thick, inside 0.8 R, inboard of the spokes |
| rim | everything else inside 0.9 R (spokes, lip, barrel, hub, nuts) |

- A material name (tyre/tire, rim/wheel, disc/rotor, caliper) overrides `rim`/`unknown` and is reported when it disagrees.
- Render colours: tyre dark grey, rim blue, disc orange, caliper red, decal green, unknown magenta. Grey = not a wheel part.
- Output: `axles` + `islands[]` = {axle, side, object, material, class, why, faces, features}.

**HPR wheel rules** (see `build.md` too):
- Wheel part order differs per slot (and sometimes front vs rear): read it from the reference import.
- Left wheels are the right wheels mirrored (`<right ID>.001` empties). Text on tyres, rims and calipers reads backwards on the left: a format limit.
- **Wheel decals** (rim lettering, centre cap, caliper badge) go **into the wheel meshes** on wheel shaders, never on the body.
- Calipers ≥ 20 mm clear of the spokes (measure the spokes only), and they don't spin (`spinnable` off).
- Discs and calipers: double-sided, with loop normals along each face (`facing.py` / `caliper_cull_view.py`). Calipers often face inward.
- Disc shader: Wheel_Opaque + library SpecularAndAO `1A_25_C4_3C` (preset `brake_disc`). The Brakedisc shader only works with its own spec/blur textures.
- Tyres: the model's own tyre with a motion-blurred BlurDiffuse (blur along the circumferential UV axis, box ±1/20) on a copy of the slot's tyre material, or the stock tyre resized (bead 10 mm under the rim lip, 8 mm inside the lip face). Track: tyre about 15 mm inside the arch lip.

## Lights: `scripts/blender/classify_lamps.py`
```
blender -b <source.blend> --python classify_lamps.py -- work\lamps.json --render renders\lamps
```
- Candidates: materials named like a light (light, lamp, led, drl, indicator, turn, brake, tail, head, reverse, fog, bulb, reflector, emissive…), materials with emission, or `--materials a,b`.
- Per island (linked faces with the same material): zone (front 30 % / rear 30 % / side), colour sampled from its base-colour texture at its UVs, **and the glass in front of it** (ray test). A clear lamp behind red glass is a tail lamp; behind amber glass it's an indicator.
- Roles → channel → preset:

| Role | Channel | Preset |
|---|---|---|
| headlight, drl | G | `lit_lamp` (or `headlight_lens`) |
| tail_brake | R+G | `lit_lamp` / `taillight_red` |
| third_brake (highest centre lamp above the tails) | R | `lit_lamp` |
| reverse | B | `lit_lamp_reverse` |
| indicator, side_repeater, housing | none (never glow) | `unlit_lamp` |
| cover_glass / red_tail_glass | glass | `headlight_glass` / `red_tail_glass` |

- The renders hide all glass, colour each role (white head, light blue DRL, red tail, pink third brake, blue reverse, orange indicator, dark housing, magenta unknown) and number the lit lamps on the right side (x ≤ 0) plus the centre. Use the numbers (`k` in the JSON) to correct roles.
- One element can have several jobs: a tail bar can be R+G+B (red, and white for reverse). Ask the user when a car has no separate reverse lamp.

**HPR light rules:**
- LightmapLights channels: **R = brake, G = headlight/running, B = reverse** (colours from `LightmappedLights{Red,Green,Blue}ChannelColour`).
- Lit lamps: the model's own lamp texture lifted with v^0.1 on the peak channel (hue kept) plus a solid 4×4 lightmap: pure G = on with the headlights, R+G = tail + brake, pure B = reverse. Multipliers: headlights ×5, tail/brake ×5, reverse ×8. Avoid solid white blocks.
- Housings, rings, bezels, indicators, side repeaters and plate lights: unlit. Check you light the lamp element, not the chrome ring around it.
- Glow scales with the diffuse: a dark lens glows dimly. Fix it with the multiplier or a lifted texture copy, not plain white.
- Tail/brake lamps must be red themselves: a white lamp texture (red only from the glass in front) reads white when off and glows pink. `apply_preset.py` makes the red-tinted copy automatically for `taillight_red` / R / RG lamps; the audit fails a non-red one.
- HPR normal maps store **X in alpha, Y in green**. For a flat normal use library `E7_A5_A4_93`; `66_B5_56_5A` and RGB-only "flat" maps tilt mirrored lamps (one half looks different). Never generate a flat-normal PNG (DXT5 tilts it).
- A lamp half wrong on one side: `probe_mirror_mats.py` compares every face with its mirror twin.
- Coplanar duplicate faces kill lit inserts: `coplanar.py`.
- **Change only what the user reported.** Unrequested light tweaks made lights duller every time.

## Glass: `scripts/blender/classify_glass.py`
Source models often put the windscreen, side windows, rear window and headlight glass on ONE material (the Z06 test did), so an
agent that keeps materials as they are fuses them. Always run `classify_glass.py --render renders\glass` (look at it), then `--assign`:
glass is put in exactly three groups, one material each: **all cabin glass** (windscreen + side + rear + front windows, windscreen
values - dark and low-reflection, cap 0.15; never `70_1E` with see-through 0, it renders opaque), **clear lamp glass** (+ engine-bay glass), **red tail glass**.
The audit fails cabin glass spread over more than one material.

| Role | Rule | Preset |
|---|---|---|
| windscreen | big panel crossing the centre line, front of the cabin | `windscreen` |
| side_windows | facing sideways at window height | `windscreen` (same ONE material as the windscreen) |
| rear_window | upright panel(s) behind the cabin | `windscreen` (same ONE material as the windscreen) |
| engine_glass | flat, upward-facing panel(s) behind the cabin (mid-engine cover) | `headlight_glass` (same values as the headlight housing glass) |
| headlight_glass | small panels in the front (or rear clear) lamp zone | `headlight_glass` |
| red_tail_glass | red panels in the rear lamp zone | `red_tail_glass` (self-illumination 0: tail glass NEVER glows) |
| reflector | small, low, red/amber, away from the tail lamps | `unlit_lamp` (never glows, never part of the tail glass) |

## Grilles, carbon, exhaust, housings
- Grilles and vents: `trim_1bit` (1-bit cut-out keeps the holes) with a normal made from the texture if the source has none.
- Carbon: `carbon` = the One:1's exterior carbon (ColourOverride_Livery with its materialDiffuse 0.017, like the Chiron and Huracan) on the car's own carbon texture, tiling baked into the UVs. Exterior plastic = `textured_trim` (Huracan exterior trim). Never `interior` outside the cabin.
- Exhaust tips: `find_exhaust.py --reference <ref> --assign` (stock exhaust values at the exhaust effects) - never the grille texture.
- Lamp housings, chrome rings, reflectors, grille cells inside a headlight: `unlit_lamp` (black lightmap, self-illumination 1).
  A lit lamp (G/R/B) is only the light-emitting element; the audit fails non-lamps whose lightmap is lit and any always-on emission.

## Badges, lettering, decals: `scripts/blender/make_badges.py`
A badge renders as a square when its texture has no transparency or sits on a shader that ignores it. Run `make_badges.py` BEFORE
`apply_preset.py`: it builds the cut-out (alpha from the material's alpha link, the texture's alpha, or brightness against a dark
background) and picks the shader: greyscale/chrome lettering -> `badge`, coloured logos -> `trim_1bit`. The audit fails any badge
or decal texture with less than 5 % transparent pixels.

## Effects: `scripts/blender/effects_tool.py`
`list` shows every effect root (EffectId, copies, positions, a kind guessed from position: front_lamp, rear_lamp, rear_centre_high,
exhaust, wheel, under, roof). Then on the user's request: `hide` (copies 5 m under the car: counts unchanged, the usual way to drop
lamp glows), `unhide`, `delete`, `duplicate --times N` (e.g. more boost flames). Select with `--id` (safest), `--root` or `--kind`.
Kinds are guesses: "exhaust" covers smoke, backfire and boost alike, so duplicate the boost by its id. Report counts before/after.

## Plate and driver
- `make_plate.py --reference <ref>`: the vanilla car's own plate (geometry, UVs, material), following the body's tilt, every corner
  1.5 mm off the body, lit with the headlights (green lightmap). Reruns replace the previous plate.
- `place_driver.py --reference <ref>`: the Driver empty is the game's driver-model anchor. On every car measured it sits ~0.36 m
  towards the centre line and ~0.80 m below the steering-wheel centre (within ~7 cm fore/aft). The tool keeps the stock driver
  relative to the steering wheel (stock driver + how far the wheel moved) and warns if that is > 10 cm off those offsets.
