param([string]$Godot = "godot")
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
$engine = Get-Command $Godot -ErrorAction Stop
$python = Get-Command python -ErrorAction Stop
$bridge = Start-Process -FilePath $python.Source -ArgumentList "godot_bridge.py" -WorkingDirectory $PSScriptRoot -PassThru -WindowStyle Hidden
try {
    Start-Sleep -Milliseconds 900
    & $engine.Source --path "$PSScriptRoot\godot_client"
} finally {
    if (-not $bridge.HasExited) { Stop-Process -Id $bridge.Id }
}
