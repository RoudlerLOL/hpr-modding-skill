# EXAMPLE ONLY: a release script from a finished mod. Replace the <PLACEHOLDERS> and the car-specific IDs before use.
# 911 GT1 release (Porsche 959 1111341, same slot: stock dialogue, stock 959 sound). Livery version only, real stats (user, 2026-11-30).
$ErrorActionPreference = "Stop"
$p = "<PROJECT_DIR>"; $sc = "$p\scripts"
$cam = "<ONE1_CAMS_DIR>"
$apollo = "<HANDLING_DONOR_UNPACKED>"
function Py { python -I @args; if ($LASTEXITCODE -ne 0) { throw "FAILED: python $args" } }
foreach ($d in "work\rl","work\rp","stage","release") { if (Test-Path "$p\$d") { Remove-Item -Recurse -Force "$p\$d" } }
# Round 1 (user, 2026-11-30): the non-livery version came out bad -> livery version only.
foreach ($v in @(@{n="livery"; src="export_livery"; w="work\rl"; pal=$true})) {
  $ms = "$p\$($v.src)\VEH_1111341_MS\VEH_1111341_MS.BIN"; if (-not (Test-Path $ms)) { throw "EXPORT MISSING: $ms" }
  "=== $($v.n)"
  Py "$sc\unpack_any.py" $ms "$p\$($v.w)" | Select-String "UNPACK"
  Py "$sc\gt1_post.py" "$p\$($v.w)" apollo $apollo | Select-Object -Last 1
  Py "$sc\gt1_post.py" "$p\$($v.w)" accurate
  if ($v.pal) { Py "$sc\gt1_post.py" "$p\$($v.w)" palette_white }
  Py "$sc\pack.py" "$p\$($v.w)" "$p\stage\$($v.n)" VEH_1111341_MS | Select-String "PACKED"
  Py "<SKILL_SCRIPTS>\bundle\swap_one1_cams.py" "$p\stage\$($v.n)\VEH_1111341_MS.BIN" $cam "$p\release\$($v.n)_accurate" | Select-String "DONE"
  Copy-Item "$p\donor_1111341\VEH_1111341_EN.BIN","$p\donor_1111341\VEH_1111341_ENCMP.BIN" "$p\release\$($v.n)_accurate\"   # stock 959 sound (flat-six turbo)
  Py "$sc\unpack_any.py" "$p\release\$($v.n)_accurate\VEH_1111341_MS.BIN" "$p\work\chk_$($v.n)" | Select-String "UNPACK"
  Py "$sc\check_f1gtr.py" "$p\work\chk_$($v.n)" "$p\work\unp_vanilla"
}
Get-ChildItem "$p\release" -Recurse -File | ForEach-Object { "{0,-20} {1,-24} {2}" -f $_.Directory.Name, $_.Name, $_.Length }
"RELEASE DONE"
