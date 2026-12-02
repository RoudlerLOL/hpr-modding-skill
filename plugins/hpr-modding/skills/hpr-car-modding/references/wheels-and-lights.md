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
- Disc shader: Wheel_Opaque + library SpecularAndAO `3C_C4_25_1A` (preset `brake_disc`). The Brakedisc shader only works with its own spec/blur textures.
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
- A taillight that should look red when off needs its own red-tinted copy of the atlas (preset `taillight_red`).
- HPR normal maps store **X in alpha, Y in green**. For a flat normal use library `E7_A5_A4_93`; `66_B5_56_5A` and RGB-only "flat" maps tilt mirrored lamps (one half looks different). Never generate a flat-normal PNG (DXT5 tilts it).
- A lamp half wrong on one side: `probe_mirror_mats.py` compares every face with its mirror twin.
- Coplanar duplicate faces kill lit inserts: `coplanar.py`.
- **Change only what the user reported.** Unrequested light tweaks made lights duller every time.
