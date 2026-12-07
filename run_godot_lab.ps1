param([Parameter(Mandatory=$true)][string]$Godot,
      [string]$Logs = (Join-Path $PSScriptRoot "run_logs"),
      [switch]$Smoke,[switch]$Headless)
$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $PSScriptRoot
$engine = (Get-Command $Godot -ErrorAction Stop).Source
$argsList = @("launch_godot_lab.py","--godot",$engine,"--logs",$Logs)
if ($Smoke) { $argsList += "--smoke" }
if ($Headless) { $argsList += "--headless" }
& python @argsList
exit $LASTEXITCODE
