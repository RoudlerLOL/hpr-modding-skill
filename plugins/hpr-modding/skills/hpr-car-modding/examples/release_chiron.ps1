# EXAMPLE ONLY: a release script from a finished mod. Replace the <PLACEHOLDERS> and the car-specific IDs before use.
# Chiron SS release (Veyron 118158, same slot: no port, stock dialogue, stock sounds, stock palette):
# export -> wing track pure lift -> vanilla (stock Veyron stats) / accurate (real Chiron SS power-to-weight, 273) -> One:1 camera
# -> stock Veyron EN/ENCMP. Stops on any failure.
$ErrorActionPreference = "Stop"
$p = "<PROJECT_DIR>"; $sc = "$p\scripts"; $hs = "<SKILL_SCRIPTS>\bundle"
$cam = "<ONE1_CAMS_DIR>"
$ms = "$p\export\VEH_118158_MS\VEH_118158_MS.BIN"
$apollo = "<HANDLING_DONOR_UNPACKED>"   # user's Apollo IE (1065267) unpacked: accurate = its handling
function Py { python -I @args; if ($LASTEXITCODE -ne 0) { throw "FAILED: python $args" } }
if (-not (Test-Path $ms)) { throw "EXPORT MISSING: $ms" }
foreach ($d in "work\r0","work\a","stage","release") { if (Test-Path "$p\$d") { Remove-Item -Recurse -Force "$p\$d" } }
# base: wing track
Py "$sc\unpack_any.py" $ms "$p\work\r0" | Select-String "UNPACK"
Py "$sc\chiron_post.py" "$p\work\r0" wing2 0.14175 0.0 1.0   # user: raise by half again (0.063 -> 0.0945 -> 0.14175); straight up, no slide (the slide ran forward in game)
Py "$sc\chiron_post.py" "$p\work\r0" cgtlogic   # one spoiler position at every speed (CGT logic)
Py "$sc\chiron_post.py" "$p\work\r0" palette4   # user: light blue, violet, walnut, silver
Py "$sc\pack.py" "$p\work\r0" "$p\stage\base" VEH_118158_MS | Select-String "PACKED"
# vanilla
Py "<SKILL_SCRIPTS>\bundle\swap_one1_cams.py" "$p\stage\base\VEH_118158_MS.BIN" $cam "$p\release\vanilla_stats" | Select-String "CAM|DONE"
# accurate
Py "$sc\unpack_any.py" "$p\stage\base\VEH_118158_MS.BIN" "$p\work\a" | Select-String "UNPACK"
Py "$sc\chiron_post.py" "$p\work\a" apollo $apollo
Py "$sc\chiron_post.py" "$p\work\a" accurate
Py "$sc\pack.py" "$p\work\a" "$p\stage\acc" VEH_118158_MS | Select-String "PACKED"
Py "<SKILL_SCRIPTS>\bundle\swap_one1_cams.py" "$p\stage\acc\VEH_118158_MS.BIN" $cam "$p\release\accurate_stats" | Select-String "CAM|DONE"
foreach ($v in "vanilla_stats","accurate_stats") { Copy-Item "$p\donor_118158\VEH_118158_EN.BIN","$p\donor_118158\VEH_118158_ENCMP.BIN" "$p\release\$v\" }
foreach ($v in "vanilla_stats","accurate_stats") {
  "=== CHECK $v"
  Py "$sc\unpack_any.py" "$p\release\$v\VEH_118158_MS.BIN" "$p\work\chk_$v" | Select-String "UNPACK"
  Py "$sc\check_chiron.py" "$p\work\chk_$v" "$p\work\donor_unpacked"
}
Get-ChildItem "$p\release" -Recurse -File | ForEach-Object { "{0,-16} {1,-24} {2}" -f $_.Directory.Name, $_.Name, $_.Length }
"RELEASE DONE"

