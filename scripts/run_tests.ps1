$ErrorActionPreference = "Stop"

$repoRoot = Split-Path -Parent $PSScriptRoot
$testTemp = Join-Path $repoRoot "Temp"
New-Item -ItemType Directory -Force -Path $testTemp | Out-Null

$env:TEMP = $testTemp
$env:TMP = $testTemp

Push-Location $repoRoot
try {
    python -m unittest discover -s tests -v
}
finally {
    Pop-Location
}
