# STATUS.md template (one per car, in the project folder)

Keep it under ~60 lines. It is the ONLY file a new session reads for this car. Overwrite "State" and "Next" each round; keep history to one line per round.

```markdown
# <Car> → <slot> (<stock car>)

## Decisions (user)
- Stats: accurate (<real figures>) · Colours: <…> · Sound: <…> · Tyres: own/vanilla · Aero: yes/no · Livery/paintable: <…>

## Files
- Current blend: `<Car>_<slot>_build.blend` (ID save: `..._IDs_as_saved.blend`, exported: `..._build_as_exported.blend`)
- Release script: `scripts\release_<car>.ps1` → `release\`
- Reference bundle: <stock VEH_<slot>_MS.BIN copy, or a finished mod on the slot>

## Key facts (this car only)
- Steering bone <name> at <pos>; wing bone <name>; wheel part order <…>
- Effects: <roots>/<copies> (reference <…>)
- Tunables: wing lift <m>, torque ×<…>, top <mph>

## State (<date>)
- <phase: pre-ID / ID'd / exported / released round N>
- Evidence: viewport <yes/no> · audit <PASS/FAIL> · exporter probe <PASS/FAIL> · re-import <checked/no> · in game (user) <yes/no/pending>
- Livery: fixed/paintable · source image + UV layer per marking · landmarks: <...>

## Next
- <the one next step, or "waiting for user's in-game test">

## Open questions for the user
- <…>

## Rounds (one line each)
- R1 <date>: <reported> → <fix script> (backup <name>)
```
