$ErrorActionPreference = "Stop"
Set-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)
$root = (Get-Location).Path
$build = Join-Path $root "package-build"
$bundle = Join-Path $root "bundle"
foreach ($dir in @($build, $bundle, (Join-Path $root "release"))) {
    if (Test-Path $dir) { Remove-Item -LiteralPath $dir -Recurse -Force }
    New-Item -ItemType Directory -Path $dir | Out-Null
}
function Download($url, $path) {
    Invoke-WebRequest -Uri $url -OutFile $path -UseBasicParsing
}
$godotVersion = "4.4.1-stable"
$base = "https://github.com/godotengine/godot-builds/releases/download/$godotVersion"
Download "$base/Godot_v4.4.1-stable_win64.exe.zip" "$build\editor.zip"
Expand-Archive "$build\editor.zip" "$build\editor"
$editor = Get-ChildItem "$build\editor" -Recurse -Filter "Godot_v4.4.1-stable_win64_console.exe" | Select-Object -First 1
if (-not $editor) { throw "Godot console editor missing" }
Download "$base/Godot_v4.4.1-stable_export_templates.tpz" "$build\templates.zip"
Expand-Archive "$build\templates.zip" "$build\templates"
$template = Get-ChildItem "$build\templates" -Recurse -Filter "windows_release_x86_64.exe" | Select-Object -First 1
if (-not $template) { throw "Windows release template missing" }
$templateDir = Join-Path $env:APPDATA "Godot\export_templates\4.4.1.stable"
New-Item -ItemType Directory -Force -Path $templateDir | Out-Null
Copy-Item $template.FullName $templateDir
python "$root\prepare_fonts.py"
if ($LASTEXITCODE -ne 0) { throw "Font preparation failed" }
& $editor.FullName --headless --path "$root\godot_client" --editor --import --quit
if ($LASTEXITCODE -ne 0) { throw "Godot import failed" }
& $editor.FullName --headless --path "$root\godot_client" --export-release "Windows Desktop" "$bundle\Clausus.exe"
if ($LASTEXITCODE -ne 0 -or !(Test-Path "$bundle\Clausus.exe") -or !(Test-Path "$bundle\Clausus.pck")) { throw "Godot export failed" }
Download "https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip" "$build\python.zip"
Expand-Archive "$build\python.zip" "$bundle\python"
# Isolated embedded runtime: no installed Python, PYTHONPATH, pip or site-packages.
Add-Content -Path "$bundle\python\python312._pth" -Value "..\game" -Encoding ascii
New-Item -ItemType Directory -Path "$bundle\game","$bundle\Licenses" | Out-Null
Get-ChildItem $root -File -Filter "*.py" | Where-Object { $_.Name -notmatch '^(test_|gui_.*smoke|stress_test|live_test|scarcity_test|windows_launcher|game_gui|main\.py|pixel_game|walk_game|report_upload)' } | Copy-Item -Destination "$bundle\game"
Copy-Item "$root\packaging\packaged_playtest.py","$root\packaging\probe_installed_bridge.py" "$bundle\game"
Copy-Item "$root\VERSION" "$bundle\VERSION"
Copy-Item "$root\godot_client\fonts\OFL.txt" "$bundle\Licenses\Noto-CJK-OFL.txt"
Copy-Item "$root\packaging\CombatLab-README.txt" "$bundle\README.txt"
Copy-Item "$root\packaging\Start-CLAUSUS.cmd","$root\packaging\Configure-CLAUSUS.cmd","$root\packaging\Feedback-CLAUSUS.cmd","$root\packaging\Update-CLAUSUS.cmd","$root\packaging\Replay-CLAUSUS.cmd" "$bundle"
Download "https://raw.githubusercontent.com/godotengine/godot/4.4.1-stable/LICENSE.txt" "$bundle\Licenses\Godot-LICENSE.txt"
Download "https://raw.githubusercontent.com/godotengine/godot/4.4.1-stable/COPYRIGHT.txt" "$bundle\Licenses\Godot-COPYRIGHT.txt"
if (!(Test-Path "$bundle\python\LICENSE.txt")) { throw "Python license missing" }
# Verify isolated imports before packaging.
& "$bundle\python\python.exe" -c "import godot_bridge, godot_chapter, magic_research, lab_observer; print('EMBEDDED_PYTHON_OK')"
if ($LASTEXITCODE -ne 0) { throw "Embedded runtime imports failed" }
$iscc = Join-Path ([Environment]::GetFolderPath("ProgramFilesX86")) "Inno Setup 6\ISCC.exe"
if (!(Test-Path $iscc)) { throw "Inno Setup compiler not installed on runner" }
$buildVersion = (Get-Content "$root\VERSION" -Raw).Trim()
& $iscc "/DBuildVersion=$buildVersion" "$root\packaging\combat_lab.iss"
if ($LASTEXITCODE -ne 0) { throw "Inno Setup compilation failed" }
$setup = Join-Path $root "release\CLAUSUS-CombatLab-Windows-x64-Setup.exe"
if (!(Test-Path $setup)) { throw "Installer output missing" }
$install = Join-Path $build "Installed Game"
$data = Join-Path $build "Test Data"
$p = Start-Process -FilePath $setup -ArgumentList @("/VERYSILENT","/SUPPRESSMSGBOXES","/NORESTART",('/DIR="' + $install + '"')) -Wait -PassThru
if ($p.ExitCode -ne 0) { throw "Installer exited $($p.ExitCode)" }
if (!(Test-Path "$install\Clausus.pck")) { throw "Installed game data missing" }
try {
    & "$install\python\python.exe" "$install\game\probe_installed_bridge.py" "$data"
    if ($LASTEXITCODE -ne 0) { Get-Content "$data\probe-bridge.log"; throw "Installed bridge wire probe failed" }
    & "$install\python\python.exe" "$install\game\packaged_playtest.py" --smoke --headless --data-dir "$data"
    if ($LASTEXITCODE -ne 0) { throw "Installed executable smoke failed" }
    $logs = Get-ChildItem "$data\Logs" -Recurse -File -Filter godot.log
    if (-not ($logs | Select-String -SimpleMatch "GODOT_BRIDGE_OK")) { throw "Installed Godot smoke marker missing" }
    Write-Output "CLAUSUS_INSTALLED_PLAYTEST_OK"
} finally {
    if (Test-Path "$data\Logs") { Get-ChildItem "$data\Logs" -Recurse -File -Include "*.log" | ForEach-Object { Write-Output $_.FullName; Get-Content $_.FullName -Tail 35 } }
}
$uninstaller = Get-ChildItem $install -Filter "unins*.exe" | Select-Object -First 1
if (-not $uninstaller) { throw "Uninstaller missing" }
$p = Start-Process -FilePath $uninstaller.FullName -ArgumentList @("/VERYSILENT","/SUPPRESSMSGBOXES","/NORESTART") -Wait -PassThru
if ($p.ExitCode -ne 0 -or (Test-Path "$install\Clausus.exe") -or !(Test-Path "$data\Logs")) { throw "Uninstall or data retention check failed" }
# Separate portable edition; no registry, no shortcuts, all project-owned data in Data.
Set-Content "$bundle\portable.flag" -Value "CLAUSUS portable"
$zip = Join-Path $root "release\CLAUSUS-CombatLab-Windows-x64-Portable.zip"
Compress-Archive -Path "$bundle\*" -DestinationPath $zip
$portable = Join-Path $build "Portable Test"
Expand-Archive -Path $zip -DestinationPath $portable
& "$portable\python\python.exe" "$portable\game\packaged_playtest.py" --smoke --headless
if ($LASTEXITCODE -ne 0 -or !(Test-Path "$portable\Data\Logs")) { throw "Portable local data smoke failed" }
if (!(Get-ChildItem "$portable\Data\Logs" -Recurse -Filter godot.log | Select-String -SimpleMatch "GODOT_BRIDGE_OK")) { throw "Portable smoke marker missing" }
$portableHash=(Get-FileHash -Algorithm SHA256 $zip).Hash.ToLowerInvariant()
$hash = (Get-FileHash -Algorithm SHA256 $setup).Hash.ToLowerInvariant()
@("$hash  CLAUSUS-CombatLab-Windows-x64-Setup.exe","$portableHash  CLAUSUS-CombatLab-Windows-x64-Portable.zip") | Set-Content "$root\release\SHA256SUMS.txt" -Encoding ascii
Write-Output "CLAUSUS_INSTALL_UNINSTALL_OK sha256=$hash"
