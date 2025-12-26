param(
  [Parameter(Mandatory=$true)][string]$ShotId
)

$project = "demo01"
$base = Join-Path (Join-Path "projects/$project/shots" $ShotId) ""
if (!(Test-Path $base)) { throw "Shot not found: $base" }

$out = Join-Path $base "outputs"
if (!(Test-Path $out)) { New-Item -ItemType Directory -Path $out | Out-Null }

$versions = @(Get-ChildItem $out -Directory | Where-Object { $_.Name -match '^v\d{4}$' } | Sort-Object Name | ForEach-Object { $_.Name })

if ($versions.Count -eq 0) { throw "No existing versions found in $out" }

$last = $versions[-1]
$lastNum = [int]($last -replace '^v','')
$newNum = $lastNum + 1
$newVer = ("v{0:D4}" -f $newNum)

$newPath = Join-Path $out $newVer
New-Item -ItemType Directory -Path (Join-Path $newPath "frames") -Force | Out-Null

@"
$newVer is created because previous version is immutable.
Do not edit older versions. Use $newVer for changes.
"@ | Set-Content (Join-Path $newPath "README.lock")

@"
{
  "shot_id": "$ShotId",
  "version": "$newVer",
  "status": "not_rendered",
  "checks": []
}
"@ | Set-Content (Join-Path $newPath "qc.json")

Write-Host "Created: $newPath"
