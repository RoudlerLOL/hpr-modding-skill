# Colours and paint

### 7.2 Colours and paint
- **Type-hash notation:** this file writes GI type hashes two ways. Engine `341E835F`, aero `45B66DA3` and engine-audio `951095a6` are the **raw bytes at `0x18`** (as `engines2.py` compares them). Palette `D33A6AF8`, paint `65BE08A6` and wing `2615887D` are the **byte-reversed display form** (as `gi_types.py` prints them). If a lookup finds nothing, try the other order.
**Ask the user first:** which colours (names or hex), how many, keep any stock ones, and whether the car is paintable or livery-only.

**The tool:** `scripts/bundle/paint_tool.py` does every normal colour change in one step, on a finished MS bundle, in place, nothing added (it asserts the entry count per type is unchanged):
```powershell
python -I "<skill>/scripts/bundle/paint_tool.py" list <VEH_slot_MS.BIN>
```
```powershell
python -I "<skill>/scripts/bundle/paint_tool.py" apply <VEH_slot_MS.BIN> <spec.json> <out_dir>
```
`list` prints the palette (layout, amount, entries in menu order) and every paint (edge/face as sRGB hex, preset, name entry, dialogue index, finish, callout). `apply` takes a JSON spec (format in the script's header): per paint `copy_from`, `edge`, `face`, `name_entry`, `dialogue_index`, `keep_preset`; plus `palette` = the new list in menu order. Run it as a release-script step after the stats/camera steps, then `list` the output to check. Tested 2026-11-30 on the Regera (list layout, recolour + 10 → 3) and the Chiron (scheme layout, recolour + 4 → 2), output re-read OK. **Not tested in game.**

#### 7.2.1 How colours are stored
Two GI types, both edited in place:
- **Palette** (one per car, type `D33A6AF8` display / `f86a3ad3` raw): the list of colours the menu shows, in order.
- **Paint** (one per colour, type `65BE08A6` display / `a608be65` raw, 384 bytes; a few are 368): the colour itself.

**Palette layouts. Check which one the slot has** (`paint_tool.py list` says):

| Layout | Slots seen | Header | Entries |
|---|---|---|---|
| **list** (most cars) | CCX 118492, Superleggera 383480, Viper 172840, 959 1111341, McLaren F1 172460 | `0x38` = 0; `0x40` = array offset (0x50), **`0x48` = amount**, `0x4C` = 16 | one paint ID per 16-byte row from `0x50`, via the link table |
| **scheme** (Veyron family) | Veyron 118158 | `0x30` = array of scheme pointers, **`0x38` and `0x3C` = amount** (set both) | each scheme is 0x60 bytes: body paint link at `+0x30`, second colour (carbon/accent parts) at `+0x40` |

On list palettes the **last entry is usually `44_55_13_00`** (928 bytes, shared by many cars, not a normal swatch). Leave it alone; it drops off when you lower the amount below it.

**Paint fields**

| Offset | Field | What to do |
|---|---|---|
| `0x1C` | self-ID | never change |
| `0x30` | colour 1 "edge" (flop/shadow tone), linear RGBA floats | your colour, darker |
| `0x40` | colour 2 "face" (main colour), linear RGBA floats | your colour |
| `0x50` | global colour-**preset** ref | **set to 0** (else the menu shows the preset's colour and ignores yours) |
| `0x68` | global colour-**name** entry (raw ID, not in the bundle) | borrow an existing one (7.2.4) |
| `0x6C` | dialogue colour index | 0 black, 1 silver/white, 2 grey/silver, 3 green, 4 red, 5 orange, 6 yellow, 7 blue, 8 purple |
| `0x100`, `0x110` | finish (two float4s, e.g. `[0.02, 0.663, 4.0, 0]` and `[0.5, 0.25, 20, 0.2]`) | meaning not confirmed (looks like spec / gloss / power). **Don't guess numbers:** `copy_from` a paint that already has the finish you want (metallic, solid, pearl) and then set the colours |
| link `0x140` (+ raw `0x170`) | police radio callout entry (type `57146CE9` → text GIs `997917E0`, "suspect in a red car") | must point at a callout that exists in this bundle; keep the host's own, or copy it along with `copy_from` |

**Colour values are linear**, not sRGB: convert each sRGB channel (`c/255`, then `≤0.04045 → /12.92`, else `((c+0.055)/1.055)^2.4`). The tool does this for hex input.
- **Edge ≈ 40–55 % of face** for metallics, e.g.:
  - sapphire: face `#0F52BA`, edge `#062664`
  - violet: face `#62369E`, edge `#240E48`
  - walnut: face `#663C22`, edge `#1C0F07`
- **Solid (non-metallic) paints:** edge = face (e.g. the Regera's green `19_CD_0A_00`).
- **Colour from the model's texture:** take the median of the paint area (the Bolide's blue was `#1756D3`).

#### 7.2.2 Recolour a colour (same amount)
1. `list` the bundle and pick a host paint per new colour: ideally one whose finish and name already fit (a blue host for a new blue).
2. Spec: `"paints": {"<host>": {"face": "#...", "edge": "#...", "dialogue_index": n}}`. Add `copy_from` first if the host's finish is wrong.
3. **A paint is shared:** a recolour changes it everywhere it's used. On the scheme layout the second colour (usually black `1E_46_04_00`) is shared by every scheme: don't recolour it unless you mean all of them.

#### 7.2.3 Change the amount
- **Fewer colours** (any number from 1 to the current amount): `"palette": [ids in menu order]` (scheme layout: `[[body, second], ...]`). The tool writes the IDs into the first rows and lowers the count. Unused paints stay in the bundle, harmless.
- **One colour only** (livery cars: F1 GTR, TVR, GT1): `"palette": ["<id>"]`. The livery covers the body, so the colour mainly sets the menu swatch, the gloss and the radio callout.
- **More colours than the slot has** (the Regera got 9 + shared on a slot with 5): the tool can't do this, because the palette array can't grow in place. The Regera did it with `examples/regera_post.py` (`colours` + `palette9`):
  1. **Replace the whole palette GI's content** with a longer palette from another car, under the host palette ID. A GI file may get longer; only the **number of entries** may not grow.
  2. **Find homes for the extra paints:** overwrite other GenesysInstance entries that **nothing outside the colour tree uses** with paint content, keeping their IDs ("retype"). On the Regera these were the colour callout GIs (`57146CE9`) and callout texts (`997917E0`).
  3. Then share 3 callout groups (red / light / dark) between all paints.
  4. The script asserts no outside user of any host. In the Regera sample, palette rows 5–7 (`19_CD_0A_00`, `17_CD_0A_00`, `1E_CE_0A_00`) are such retyped hosts.
  - The number of spare hosts sets the limit. This is the riskiest colour change: ask the user first and say it's a bigger job.

#### 7.2.4 Names and radio callouts
- **The menu name** comes from `0x68`, a global colour-name entry. Borrow one from any stock car with the name you want (e.g. stock CCX blue `CD_78_04_00` + dialogue 7; Veyron white `21_46_04_00` + dialogue 1). `paint_tool.py list` on any pack mod shows its paints' `0x68` values to borrow.
- **A brand-new name** needs the game language file `UI\LANGUAGE\0001.BNDL` (locked; unlock a copy). `scripts/bundle/lang_rename.py` renames one UI string at the same or shorter byte length. It changes the name **for every car using that entry**, so only do it on request.
- `0x6C` decides which colour word the police radio says; keep it matched to the colour.

#### 7.2.5 Paintable vs livery, gloss
- **Paintable** = body parts on the slot's `PaintGloss` shader (section 8) with no diffuse; the palette colour shows directly.
- **Livery** = `Livery_Wrap` on the slot's own paint. The livery texture shows, and gloss comes from the paint's finish fields (F1: black paint `0x100`/`0x110` ×1.3 for more shine; field meaning is a guess).
- A paintable variant of a livery car = the livery material on the stock body paint values with no diffuse (`make_paintable.py`). The TVR paintable looked bad; the user now prefers **livery only** for liveried cars.
- Never use ColourOverride shaders on liveries (section 2).

#### 7.2.6 Check after every colour change
- `paint_tool.py list` on the output: amount, order, preset 0 on every changed paint, names and dialogue indexes as intended.
- Entry count per type unchanged (the tool asserts it; `cmp_bundles.py` against the input shows only the palette and paint GIs differ).
- Report "not tested in game". The user checks the menu swatches, names and in-race colour.

**Older one-off scripts** (same technique, hard-coded IDs): `chiron_post.py palette4`, `regera_post.py palette9`, `f1gtr_post.py palette_black`, `gt1_post.py palette_white`, `tvr_post.py palette_sapphire`, `agera_r\white_swatch.py` (copies a white paint from another car's bundle), `bolide\paint_swatch.py`. Use `paint_tool.py` instead unless you need the "more colours" trick.
